# Tableau de bord TraceForum : ordre d'intervention et participation par forum
# Lancement : streamlit run app.py

import altair as alt
import pandas as pd
import streamlit as st

st.set_page_config(page_title="TraceForum", layout="wide")


# Chargement des fichiers (mis en cache pour ne pas les relire à chaque clic)
@st.cache_data
def charger_donnees():
    indic = pd.read_csv("data/results/indicateurs_forums.csv")
    indic = indic.sort_values("indice", ascending=False)

    events = pd.read_csv("data/unified/events.csv", parse_dates=["event_time"])
    events = events[events["event_time"] < "2010-01-01"]

    messages = events[
        events["action"].isin(["post_message", "reply_message"])
        & events["message_id"].notna()
        & events["forum_id"].isin(indic["forum_id"])
    ]
    return indic, events, messages


def fr(valeur, decimales=1):
    """Affiche un nombre avec une virgule : 37.7 -> 37,7"""
    return f"{valeur:.{decimales}f}".replace(".", ",")


indic, events, messages = charger_donnees()

# En-tête
st.caption("TraceForum · Tableau de bord enseignant")
st.title("Dans quels forums intervenir en priorité ?")
st.write(f"Traces du 12 février au 11 mai 2009. {len(indic)} forums analysés (au moins 20 messages).")

# ---------------------------------------------------------------
# Étape 1 : chiffres clés
# ---------------------------------------------------------------
premier = indic.iloc[0]
a_traiter = (indic["niveau"] != "Faible").sum()
sans_reponse = (indic["sans_reponse"] * indic["nb_messages"]).sum() / indic["nb_messages"].sum()

col1, col2, col3, col4 = st.columns(4)
col1.metric("Forum à traiter en premier", f"Forum {int(premier['forum_id'])}", border=True)
col2.metric("Forums urgents ou à surveiller", f"{a_traiter} sur {len(indic)}", border=True)
col3.metric("Messages sans réponse", f"{fr(sans_reponse)} %", border=True)
col4.metric("Messages analysés", len(messages), border=True)

# ---------------------------------------------------------------
# Étape 2 : Figure 1 - ordre d'intervention par forum
# Barres horizontales triées par indice, une couleur par niveau.
# ---------------------------------------------------------------
COULEURS = {"Urgent": "#B4460F", "À surveiller": "#E0A030", "Faible": "#A9B4C0"}

indic["forum"] = "Forum " + indic["forum_id"].astype(int).astype(str)

gauche, droite = st.columns([3, 2], gap="large")

with gauche:
    st.subheader("Figure 1 · Ordre d'intervention par forum")
    st.caption("Indice de priorité sur 100 : plus il est élevé, plus l'intervention est urgente.")

    figure1 = (
        alt.Chart(indic)
        .mark_bar(cornerRadiusEnd=3)
        .encode(
            x=alt.X("indice:Q", title="Indice de priorité (sur 100)", scale=alt.Scale(domain=[0, 100]),
                   axis=alt.Axis(values=list(range(0, 101, 10)))),
            y=alt.Y("forum:N", sort="-x", title=None, axis=alt.Axis(labelOverlap=False)),
            color=alt.Color(
                "niveau:N",
                title="Niveau",
                scale=alt.Scale(domain=list(COULEURS), range=list(COULEURS.values())),
                legend=alt.Legend(orient="bottom"),
            ),
            tooltip=[
                alt.Tooltip("forum:N", title="Forum"),
                alt.Tooltip("indice:Q", title="Indice", format=".1f"),
                alt.Tooltip("sans_reponse:Q", title="Sans réponse (%)", format=".1f"),
                alt.Tooltip("delai_median_h:Q", title="Délai médian (h)", format=".1f"),
            ],
        )
        .properties(height=520)
    )
    st.altair_chart(figure1, width="stretch")

# ---------------------------------------------------------------
# Étape 3 : détail du forum choisi et Figure 2 - participation
# Taux de participation = auteurs ÷ utilisateurs présents × 100
# Part d'un utilisateur = ses messages ÷ messages du forum × 100
# ---------------------------------------------------------------
with droite:
    forum_choisi = st.selectbox("Choisir un forum", indic["forum"], index=0)
    ligne = indic[indic["forum"] == forum_choisi].iloc[0]
    forum_id = ligne["forum_id"]

    presents = events.loc[events["forum_id"] == forum_id, "user_id"].nunique()
    parts = (
        messages.loc[messages["forum_id"] == forum_id, "user_id"]
        .value_counts()
        .rename_axis("utilisateur")
        .reset_index(name="messages")
    )
    parts["part"] = parts["messages"] / parts["messages"].sum() * 100
    taux = len(parts) / presents * 100

    BADGES = {"Urgent": "red", "À surveiller": "orange", "Faible": "gray"}
    st.badge(f"Rang {int(ligne['ordre'])} · {ligne['niveau']}", color=BADGES[ligne["niveau"]])

    c1, c2 = st.columns(2)
    c1.metric("Indice de priorité", fr(ligne["indice"]), border=True)
    c2.metric("Taux de participation", f"{fr(taux)} %", border=True)
    c3, c4 = st.columns(2)
    c3.metric("Sans réponse", f"{fr(ligne['sans_reponse'])} %", border=True)
    c4.metric("Délai médian", f"{fr(ligne['delai_median_h'])} h", border=True)

    st.caption(f"{len(parts)} auteurs sur {presents} utilisateurs présents, pour {int(ligne['nb_messages'])} messages.")

    st.subheader("Figure 2 · Participation par utilisateur")
    figure2 = (
        alt.Chart(parts)
        .mark_bar(color="#1F5FA8", cornerRadiusEnd=3)
        .encode(
            x=alt.X("part:Q", title="Part des messages du forum (%)"),
            y=alt.Y("utilisateur:N", sort="-x", title=None, axis=alt.Axis(labelOverlap=False)),
            tooltip=[
                alt.Tooltip("utilisateur:N", title="Utilisateur"),
                alt.Tooltip("messages:Q", title="Messages"),
                alt.Tooltip("part:Q", title="Part (%)", format=".1f"),
            ],
        )
        .properties(height=max(160, 32 * len(parts)))
    )
    st.altair_chart(figure2, width="stretch")

# ---------------------------------------------------------------
# Étape 4 : Tableau 1 - détail du classement
# ---------------------------------------------------------------
st.subheader("Tableau 1 · Détail du classement")

tableau = indic[["ordre", "forum_id", "nb_messages", "sans_reponse", "delai_median_h", "indice", "niveau"]].rename(
    columns={
        "ordre": "Ordre",
        "forum_id": "Forum",
        "nb_messages": "Messages",
        "sans_reponse": "Sans réponse (%)",
        "delai_median_h": "Délai médian (h)",
        "indice": "Indice",
        "niveau": "Niveau",
    }
)
tableau["Forum"] = tableau["Forum"].astype(int)


def couleur_niveau(niveau):
    """Fond de la couleur du niveau, texte lisible en thème clair comme sombre."""
    texte = "#FFFFFF" if niveau == "Urgent" else "#18212B"
    return f"background-color: {COULEURS[niveau]}; color: {texte}; font-weight: 600"


tableau_style = tableau.style.map(couleur_niveau, subset=["Niveau"]).format(
    {"Sans réponse (%)": "{:.1f}", "Délai médian (h)": "{:.1f}", "Indice": "{:.1f}"}
)
st.dataframe(tableau_style, hide_index=True, width="stretch")
st.caption(
    "Indice = 40 % messages sans réponse + 25 % délai + 20 % irrégularité + 15 % dépendance à un auteur. "
    "L'irrégularité entre dans le calcul sans être affichée."
)