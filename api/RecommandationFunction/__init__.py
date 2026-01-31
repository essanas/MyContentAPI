import logging
import azure.functions as func
import json
import os
import pickle
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

# --- 1. CHARGEMENT DU MODÈLE (Global Scope) ---
model_data = None
article_map = None 

def load_model():
    """Charge le pickle et prépare les index pour la rapidité."""
    global model_data, article_map
    if model_data is None:
        try:
            # Chemin absolu dynamique pour éviter les erreurs de chemin
            file_path = os.path.join(os.path.dirname(os.path.realpath(__file__)), '../reco_artifacts.pkl')
            logging.info(f"Chargement du modèle depuis : {file_path}")
            
            with open(file_path, "rb") as f:
                model_data = pickle.load(f)
            
            # Création du map pour convertir ID article -> Index Matrice
            article_map = {art_id: i for i, art_id in enumerate(model_data["article_ids"])}
            
            logging.info(f"Modèle chargé ! {len(article_map)} articles disponibles.")
            logging.info(f"Historique utilisateur chargé : {len(model_data['user_history'])} users connus.")
        except Exception as e:
            logging.error(f"FATAL: Erreur de chargement du modèle : {e}")
            raise e

# --- 2. LOGIQUE DE RECOMMANDATION ---

def recommend_popular(top_k=5):
    """Retourne les articles populaires (Fallback)"""
    # On force la conversion en 'int' Python standard pour éviter les erreurs JSON
    return [int(x) for x in model_data["popular_articles"][:top_k]]

def recommend_content_based(user_id, top_k=5):
    """
    Calcule le vecteur moyen de l'utilisateur et trouve les articles similaires.
    """
    try:
        # 1. Récupérer l'historique
        # Attention : user_id doit être un int ici pour matcher les clés du dictionnaire
        history = model_data["user_history"].get(user_id, [])
        
        if not history:
            logging.warning(f"User {user_id} : Pas d'historique trouvé dans le pickle.")
            return None # Déclenche le fallback
            
        logging.info(f"User {user_id} : Historique trouvé ({len(history)} articles lus).")

        # 2. Retrouver les vecteurs (embeddings)
        embeddings_matrix = model_data["embeddings_matrix"]
        
        # On convertit les IDs d'articles en index de matrice
        valid_indices = [article_map[art_id] for art_id in history if art_id in article_map]
        
        if not valid_indices:
            logging.warning(f"User {user_id} : Aucun article de l'historique n'a d'embedding correspondant.")
            return None
            
        # 3. Calculer le profil utilisateur (Moyenne)
        user_profile = np.mean(embeddings_matrix[valid_indices], axis=0).reshape(1, -1)
        
        # 4. Calculer la similarité
        scores = cosine_similarity(user_profile, embeddings_matrix)[0]
        
        # 5. Exclure les articles déjà lus
        for idx in valid_indices:
            scores[idx] = -1.0
            
        # 6. Trier et prendre le Top K
        top_indices = scores.argsort()[::-1][:top_k]
        
        # Convertir les index en vrais IDs (conversion int native pour JSON)
        article_ids_list = model_data["article_ids"]
        recommendations = [int(article_ids_list[i]) for i in top_indices]
        
        return recommendations

    except Exception as e:
        logging.error(f"Erreur dans le Content-Based : {e}")
        return None 

# --- 3. POINT D'ENTRÉE ---

def main(req: func.HttpRequest) -> func.HttpResponse:
    # Initialisation
    try:
        load_model()
    except Exception as e:
        return func.HttpResponse(f"Server Error (Model Load): {str(e)}", status_code=500)

    # Récupération User ID
    user_id_raw = req.params.get('user_id')
    if not user_id_raw:
        try:
            req_body = req.get_json()
            user_id_raw = req_body.get('user_id')
        except ValueError:
            pass

    if not user_id_raw:
        return func.HttpResponse("Veuillez fournir un paramètre 'user_id'.", status_code=400)

    try:
        # --- CORRECTION CRITIQUE ---
        # On force la conversion en INT car le pickle utilise des clés int
        user_id = int(user_id_raw)
        
        logging.info(f"Traitement pour User ID : {user_id} (Type: {type(user_id)})")
        
        # A. Tenter Content-Based
        recos = recommend_content_based(user_id, top_k=5)
        
        if recos:
            model_name = "Content-Based"
            logging.info(f"Succès Content-Based pour {user_id}")
        else:
            # B. Fallback Popularité
            recos = recommend_popular(top_k=5)
            model_name = "Popularity (Cold Start)"
            logging.info(f"Fallback Popularité pour {user_id}")
            
        response = {
            "user_id": user_id,
            "recommendations": recos,
            "model_used": model_name
        }
        
        # Utilisation de json.dumps pour garantir une réponse propre
        return func.HttpResponse(
            json.dumps(response), 
            mimetype="application/json",
            status_code=200
        )

    except ValueError:
        return func.HttpResponse("User ID invalide (doit être un nombre entier).", status_code=400)
    except Exception as e:
        logging.error(f"Erreur API inattendue : {e}")
        return func.HttpResponse("Erreur interne du serveur.", status_code=500)