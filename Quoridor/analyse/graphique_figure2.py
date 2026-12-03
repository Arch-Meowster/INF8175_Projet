"""
Figure 2 : temps restant après chaque coup, selon la profondeur.

Utilisation (depuis le dossier analyse), après partie_temps.py :
    python graphique_figure2.py
"""

import os
import csv
import matplotlib.pyplot as plt

DOSSIER_ICI = os.path.dirname(os.path.abspath(__file__))
DOSSIER_RESULTATS = os.path.join(DOSSIER_ICI, "resultats")

# (mode, texte de la légende, couleur, style de ligne, marqueur)
COURBES = [
    ("3",     "Profondeur 3",       "#257de0", "-",  "o"),
    ("4",     "Profondeur 4",       "#f47230", "--", "s"),
    ("5",     "Profondeur 5",       "#00b894", "-.", "^"),
    ("final", "Gestion finale",     "#f2a600", ":",  "D"),
]


def virgule(nombre):
    return f"{nombre:.1f}".replace(".", ",")


def main():
    plt.rcParams.update({"font.size": 8})
    figure, axe = plt.subplots(figsize=(3.4, 2.7))
    tableau = []

    for mode, etiquette, couleur, style, marqueur in COURBES:
        chemin = os.path.join(DOSSIER_RESULTATS, "temps_" + mode + ".csv")
        if not os.path.exists(chemin):
            continue

        coups = []
        temps = []
        durees = []
        resultat = "en cours"
        with open(chemin, newline="", encoding="utf-8") as fichier:
            for ligne in csv.DictReader(fichier):
                coups.append(int(ligne["coup"]))
                temps.append(float(ligne["temps_restant"]))
                if int(ligne["coup"]) > 0:
                    durees.append(float(ligne["duree"]))
                if ligne["resultat"] != "":
                    resultat = ligne["resultat"]

        axe.plot(coups, temps, color=couleur, linestyle=style, marker=marqueur,
                 markersize=2.5, linewidth=1.5, label=etiquette)

        # Un gros X là où le temps est épuisé
        if resultat == "temps épuisé":
            axe.plot(coups[-1], temps[-1], marker="X", markersize=8,
                     color=couleur, clip_on=False)

        if len(durees) > 0:
            tableau.append([etiquette, len(durees), virgule(sum(durees)),
                            virgule(sum(durees) / len(durees)),
                            virgule(max(durees)), virgule(temps[-1]), resultat])

    if len(tableau) == 0:
        print("Aucun fichier temps_*.csv dans", DOSSIER_RESULTATS)
        return

    axe.set_xlabel("Coup de l'agent")
    axe.set_ylabel("Temps restant (s)")
    axe.set_ylim(-20, 950)
    axe.grid(axis="y", color="#e5e5e5", linewidth=0.6)
    axe.set_axisbelow(True)
    axe.spines["top"].set_visible(False)
    axe.spines["right"].set_visible(False)
    axe.legend(loc="lower center", bbox_to_anchor=(0.45, 1.0), ncol=2,
               frameon=False, fontsize=7)

    figure.tight_layout()
    figure.savefig(os.path.join(DOSSIER_RESULTATS, "figure2.pdf"))
    figure.savefig(os.path.join(DOSSIER_RESULTATS, "figure2.png"), dpi=300)

    titres = ["Mode", "Coups", "Temps total (s)", "Temps moyen par coup (s)",
              "Coup le plus long (s)", "Temps restant (s)", "Résultat"]

    chemin = os.path.join(DOSSIER_RESULTATS, "figure2_tableau.csv")
    with open(chemin, "w", newline="", encoding="utf-8-sig") as fichier:
        ecrivain = csv.writer(fichier, delimiter=";")
        ecrivain.writerow(titres)
        for ligne in tableau:
            ecrivain.writerow(ligne)

    print(" | ".join(titres))
    for ligne in tableau:
        textes = []
        for valeur in ligne:
            textes.append(str(valeur))
        print(" | ".join(textes))


if __name__ == "__main__":
    main()
