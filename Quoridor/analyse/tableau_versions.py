"""
Tableau 3 : résultats de ton agent final contre chaque adversaire.

Mettre les JSON des matchs dans analyse/matchs/ (seulement des parties jouées
avec ta version FINALE corrigée).

Utilisation (depuis le dossier analyse) :
    python tableau_versions.py
"""

import os
import csv
import json

DOSSIER_ICI = os.path.dirname(os.path.abspath(__file__))
DOSSIER_MATCHS = os.path.join(DOSSIER_ICI, "matchs")
DOSSIER_RESULTATS = os.path.join(DOSSIER_ICI, "resultats")

NOM_AGENT = "mymeowmeow"
TEMPS_TOTAL = 900


def lire_match(chemin):
    with open(chemin) as fichier:
        partie = json.load(fichier)
    etapes = partie["steps"]
    joueurs = etapes[0]["players"]

    # Le premier joueur de la liste est le blanc, le deuxième est le noir
    if joueurs[0]["name"].startswith(NOM_AGENT):
        moi = joueurs[0]
        adversaire = joueurs[1]
        couleur = "blanc"
    elif joueurs[1]["name"].startswith(NOM_AGENT):
        moi = joueurs[1]
        adversaire = joueurs[0]
        couleur = "noir"
    else:
        return None

    identifiant = str(moi["id"])

    # Le nom dans le JSON finit par _1 ou _2 : on l'enlève
    nom_adversaire = adversaire["name"][:-2]

    # Nombre de coups de ton agent et temps utilisé
    coups = 0
    for i in range(len(etapes) - 1):
        if str(etapes[i]["active_player"]["id"]) == identifiant:
            coups = coups + 1
    temps_utilise = TEMPS_TOTAL - etapes[-1]["remaining_time"][identifiant]

    # Gagnant
    scores = etapes[-1]["scores"]
    rangee_atteinte = False
    for cle in scores:
        if scores[cle] == 1.0:
            rangee_atteinte = True

    gagnants = []
    if "final_summary" in partie:
        gagnants = partie["final_summary"].get("winners_id", [])

    if len(gagnants) == 1:
        if str(gagnants[0]) == identifiant:
            resultat = "V"
        else:
            resultat = "D"
        # Victoire sans que personne n'atteigne sa rangée : temps ou erreur
        if rangee_atteinte == False:
            resultat = resultat + "*"
    elif scores[identifiant] == 1.0:
        resultat = "V"
    elif rangee_atteinte:
        resultat = "D"
    else:
        resultat = "inachevée"

    return nom_adversaire, couleur, resultat, coups, temps_utilise


def main():
    if not os.path.isdir(DOSSIER_MATCHS):
        print("Crée le dossier", DOSSIER_MATCHS, "et mets-y les JSON")
        return

    # cases[adversaire][couleur] = texte à mettre dans le tableau
    cases = {}

    for nom_fichier in sorted(os.listdir(DOSSIER_MATCHS)):
        if not nom_fichier.endswith(".json"):
            continue
        match = lire_match(os.path.join(DOSSIER_MATCHS, nom_fichier))
        if match is None:
            print("Agent absent, fichier ignoré :", nom_fichier)
            continue

        adversaire, couleur, resultat, coups, temps = match
        texte = resultat + " (" + str(coups) + " coups, " + str(round(temps)) + " s)"
        print(adversaire, "| agent en", couleur, "|", texte, "|", nom_fichier)

        if adversaire not in cases:
            cases[adversaire] = {"blanc": "-", "noir": "-"}
        if cases[adversaire][couleur] != "-":
            print("  ATTENTION : deux parties pour la même case, la dernière est gardée")
        cases[adversaire][couleur] = texte

    if len(cases) == 0:
        print("Aucun match trouvé.")
        return

    os.makedirs(DOSSIER_RESULTATS, exist_ok=True)

    chemin = os.path.join(DOSSIER_RESULTATS, "tableau_versions.csv")
    with open(chemin, "w", newline="", encoding="utf-8-sig") as fichier:
        ecrivain = csv.writer(fichier, delimiter=";")
        ecrivain.writerow(["Adversaire", "Agent en blanc", "Agent en noir"])
        for adversaire in sorted(cases):
            ecrivain.writerow([adversaire, cases[adversaire]["blanc"],
                               cases[adversaire]["noir"]])

    chemin = os.path.join(DOSSIER_RESULTATS, "tableau_versions.tex")
    with open(chemin, "w", encoding="utf-8") as fichier:
        fichier.write("\\begin{tabular}{lll}\n\\hline\n")
        fichier.write("Adversaire & Agent en blanc & Agent en noir \\\\\n\\hline\n")
        for adversaire in sorted(cases):
            # En LaTeX, le caractère _ doit être précédé d'une barre oblique
            nom = adversaire.replace("_", "\\_")
            fichier.write(nom + " & " + cases[adversaire]["blanc"] + " & "
                          + cases[adversaire]["noir"] + " \\\\\n")
        fichier.write("\\hline\n\\end{tabular}\n")

    print("\nTableaux écrits dans", DOSSIER_RESULTATS)


if __name__ == "__main__":
    main()
