import streamlit as st
import requests
import pandas as pd

# --- CONFIGURATION DE LA PAGE ---
st.set_page_config(
    page_title="MyContent Recommender",
    page_icon="✨",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- CSS PERSONNALISÉ (THEME PÂLE & HARMONISÉ) ---
st.markdown("""
<style>
    /* 1. Fond principal doux */
    .stApp {
        background-color: #F8F9FA; /* Gris très pâle, quasi blanc */
        color: #31333F; /* Gris foncé pour le texte (lisible) */
    }
    
    /* 2. Style de la barre latérale */
    [data-testid="stSidebar"] {
        background-color: #FFFFFF;
        border-right: 1px solid #EDEFF2;
    }

    /* 3. Style des KPIs (Métriques) */
    div[data-testid="metric-container"] {
        background-color: #FFFFFF;
        border: 1px solid #E0E0E0;
        box-shadow: 0 2px 4px rgba(0,0,0,0.02); /* Ombre très légère */
        padding: 15px;
        border-radius: 10px;
    }
    [data-testid="stMetricLabel"] {
        color: #6C757D; /* Gris moyen doux */
    }

    /* 4. STYLE DES CARTES ARTICLES (Le point clé) */
    .article-card {
        background-color: #FFFFFF;
        padding: 20px;
        border-radius: 12px;
        margin-bottom: 15px;
        border: 1px solid #F0F0F0;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.04); /* Effet de lévitation douce */
        transition: transform 0.2s; /* Petite animation si on pouvait survoler */
        display: flex;
        align-items: center;
        justify-content: space-between;
    }
    
    /* Le badge avec le numéro d'article (Pastel) */
    .article-badge {
        background-color: #E3F2FD; /* Bleu très pâle */
        color: #1565C0; /* Bleu plus soutenu pour le texte */
        padding: 8px 16px;
        font-family: sans-serif;
        font-weight: 600;
        border-radius: 8px;
        font-size: 0.95em;
        letter-spacing: 0.5px;
    }
    
    .article-text {
        color: #555555;
        font-size: 0.9em;
        font-style: italic;
    }

    /* 5. Ajustement des titres */
    h1, h2, h3 {
        color: #2C3E50 !important;
        font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif;
    }
    
    /* Boutons */
    .stButton > button {
        border-radius: 8px;
    }
</style>
""", unsafe_allow_html=True)

# --- BARRE LATÉRALE (CONFIGURATION) ---
with st.sidebar:
    st.header("⚙️ Paramètres")
    st.markdown("---")
    
    # Choix de l'environnement
    env = st.radio("Connexion API :", ["Local", "Azure Cloud"], index=0)
    
    if env == "Local":
        default_url = "http://localhost:7071/api/RecommandationFunction"
        st.success("🟢 Mode Local")
    else:
        # Mettez ici votre URL Azure
        default_url = "https://votre-app.azurewebsites.net/api/RecommandationFunction"
        st.info("☁️ Mode Cloud")

    # Champ d'URL
    api_url = st.text_input("Endpoint :", value=default_url)
    
    st.markdown("---")
    st.caption("MyContent • Projet 9")

# --- ZONE PRINCIPALE ---
st.title("MyContent Recommender")
st.markdown("""
<div style='background-color: #E8F5E9; padding: 15px; border-radius: 10px; color: #2E7D32; margin-bottom: 20px;'>
    <strong>✨ Bienvenue !</strong> Ce dashboard utilise une I.A. hybride pour analyser les préférences de lecture.
</div>
""", unsafe_allow_html=True)

col_left, col_right = st.columns([1, 2], gap="large")

# --- COLONNE GAUCHE : SÉLECTION ---
with col_left:
    st.subheader("👤 Utilisateur")
    
    with st.container():
        # J'utilise un container pour grouper visuellement
        st.write("Entrez l'identifiant du lecteur pour générer des suggestions.")
        
        with st.form("user_form"):
            user_id = st.number_input(
                "ID Client", 
                min_value=0, 
                value=5, 
                step=1
            )
            
            # Un espace vide pour aérer
            st.write("") 
            
            submitted = st.form_submit_button("✨ Générer les recommandations", type="primary", use_container_width=True)

    st.markdown("---")
    with st.expander("ℹ️ Comment ça marche ?"):
        st.markdown("""
        **Logique de l'algorithme :**
        1. **Content-Based :** Si l'utilisateur a un historique, on cherche des articles similaires (Cosinus).
        2. **Popularité :** Si l'utilisateur est nouveau, on propose les "Best-Sellers".
        """)

# --- COLONNE DROITE : RÉSULTATS ---
if submitted:
    with col_right:
        if not api_url:
            st.error("⚠️ URL manquante.")
        else:
            with st.spinner('Analyse des préférences en cours...'):
                try:
                    full_url = f"{api_url}?user_id={user_id}"
                    response = requests.get(full_url, timeout=10)
                    
                    if response.status_code == 200:
                        data = response.json()
                        recos = data.get("recommendations", [])
                        model_used = data.get("model_used", "Inconnu")
                        
                        # --- KPIs ÉLÉGANTS ---
                        k1, k2 = st.columns(2)
                        with k1:
                            st.metric("Cible", f"User #{user_id}")
                        with k2:
                            st.metric("Algorithme", model_used)
                        
                        st.markdown("### 📚 Articles Suggérés")
                        
                        # --- CARTES ARTICLES (DESIGN PÂLE) ---
                        if recos:
                            for art_id in recos:
                                # Injection HTML pour le design "Carte"
                                st.markdown(f"""
                                <div class="article-card">
                                    <div class="article-badge">Article #{art_id}</div>
                                    <div class="article-text">Recommandation I.A. • Score élevé</div>
                                </div>
                                """, unsafe_allow_html=True)
                        else:
                            st.warning("Aucune recommandation trouvée.")
                            
                        # Debug discret
                        with st.expander("Données techniques (JSON)"):
                            st.json(data)

                    else:
                        st.error(f"Erreur {response.status_code}")
                        st.text(response.text)
                        
                except requests.exceptions.ConnectionError:
                    st.error("Impossible de joindre l'API.")
                    st.info("Vérifiez 'func start'.")
                except Exception as e:
                    st.error(f"Erreur : {e}")

elif not submitted:
    # État vide (Placeholder) élégant
    with col_right:
        st.info("👈 En attente de saisie...")