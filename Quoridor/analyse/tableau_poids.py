"""
Rassemble tous les fichiers resultats/poids_*.csv en un seul tableau.

Utilisation (depuis le dossier analyse) :
    python tableau_poids.py

Sorties : resultats/tableau_poids.csv et resultats/tableau_poids.tex
Case : V = victoire, D = défaite, puis le nombre de coups de ton agent.
"""

import os
import csv

DOSSIER_ICI = os.path.dirname(os.path.abspath(__file__))
DOSSIER_RESULTATS = os.path.join(DOSSIER_ICI, "resultats")


def texte_case(ligne):
    if ligne["resultat"] == "victoire":
        lettre = "V"
    elif ligne["resultat"] == "défaite":
        lettre = "D"
    else:
        lettre = "?"
    return lettre + " (" + ligne["mes_coups"] + " coups)"


def main():
    # cases[(profondeur, poids)][couleur] = texte
    cases = {}

    for nom in os.listdir(DOSSIER_RESULTATS):
        if not (nom.startswith("poids_") and nom.endswith(".csv")):
            continue
        chemin = os.path.join(DOSSIER_RESULTATS, nom)
        with open(chemin, encoding="utf-8") as fichier:
            for ligne in csv.DictReader(fichier, delimiter=";"):
                # Les fichiers de la première version n'avaient pas la
                # colonne profondeur : ils étaient à profondeur 3
                profondeur = 3
                if "profondeur" in ligne:
                    profondeur = int(ligne["profondeur"])
                cle = (profondeur, float(ligne["poids_murs"]))
                if cle not in cases:
                    cases[cle] = {}
                cases[cle][ligne["couleur"]] = texte_case(ligne)

    if len(cases) == 0:
        print("Aucun fichier poids_*.csv dans", DOSSIER_RESULTATS)
        return

    lignes = []
    for cle in sorted(cases):
        profondeur = cle[0]
        poids = cle[1]
        blanc = cases[cle].get("blanc", "-")
        noir = cases[cle].get("noir", "-")
        lignes.append([profondeur, poids, blanc, noir])

    entete = ["Profondeur", "Poids des murs", "Blanc", "Noir"]

    chemin_csv = os.path.join(DOSSIER_RESULTATS, "tableau_poids.csv")
    with open(chemin_csv, "w", newline="", encoding="utf-8-sig") as fichier:
        ecrivain = csv.writer(fichier, delimiter=";")
        ecrivain.writerow(entete)
        for ligne in lignes:
            ecrivain.writerow(ligne)

    chemin_tex = os.path.join(DOSSIER_RESULTATS, "tableau_poids.tex")
    with open(chemin_tex, "w", encoding="utf-8") as fichier:
        fichier.write("\\begin{tabular}{cccc}\n\\hline\n")
        fichier.write(" & ".join(entete) + " \\\\\n\\hline\n")
        for ligne in lignes:
            textes = []
            for valeur in ligne:
                textes.append(str(valeur))
            fichier.write(" & ".join(textes) + " \\\\\n")
        fichier.write("\\hline\n\\end{tabular}\n")

    print(entete)
    for ligne in lignes:
        print(ligne)


if __name__ == "__main__":
    main()
