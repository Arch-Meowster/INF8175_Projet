"""
Figure 1 : nombre moyen de noeuds visités selon la profondeur et la variante.

Utilisation (depuis le dossier analyse), après banc_essai.py :
    python graphique_figure1.py

Crée dans resultats/ : figure1.pdf, figure1.png, figure1_tableau.csv et
figure1_tableau.tex
"""

import os
import csv
import matplotlib.pyplot as plt

DOSSIER_ICI = os.path.dirname(os.path.abspath(__file__))
DOSSIER_RESULTATS = os.path.join(DOSSIER_ICI, "resultats")

# (nom dans le CSV, texte de la légende, couleur : du pâle au foncé)
CONFIGS = [
    ("minimax",        "Minimax seul",      "#84b9f3"),
    ("alpha_beta",     "+ alpha-bêta",      "#338ced"),
    ("alpha_beta_tri", "+ tri par cache",   "#1b64be"),
    ("final",          "+ table de transp.", "#0e3d7e"),
]


# Même valeur que dans banc_essai.py
PROFONDEUR_MAX_MINIMAX = 4


def lire_resultats():
    lignes = []
    for nom_fichier in sorted(os.listdir(DOSSIER_RESULTATS)):
        if nom_fichier.startswith("figure1_prof") and nom_fichier.endswith(".csv"):
            with open(os.path.join(DOSSIER_RESULTATS, nom_fichier), newline="") as fichier:
                for ligne in csv.DictReader(fichier):
                    lignes.append(ligne)
    return lignes


def positions_completes(lignes, profondeur):
    # On garde seulement les positions où toutes les variantes prévues ont
    # fini, sinon on comparerait des moyennes sur des positions différentes.
    attendu = len(CONFIGS)
    if profondeur > PROFONDEUR_MAX_MINIMAX:
        attendu = len(CONFIGS) - 1

    compte = {}
    for ligne in lignes:
        if int(ligne["profondeur"]) == profondeur:
            position = ligne["position"]
            if position not in compte:
                compte[position] = 0
            compte[position] = compte[position] + 1

    completes = []
    for position in compte:
        if compte[position] >= attendu:
            completes.append(position)
    return completes


def moyenne(lignes, profondeur, config, positions, colonne):
    # Retourne None si cette variante n'a pas été mesurée
    total = 0.0
    nombre = 0
    for ligne in lignes:
        if (int(ligne["profondeur"]) == profondeur and ligne["config"] == config
                and ligne["position"] in positions):
            total = total + float(ligne[colonne])
            nombre = nombre + 1
    if nombre == 0:
        return None
    return total / nombre


def virgule(nombre, decimales):
    # Écrit un nombre à la française : 5,42
    texte = f"{nombre:.{decimales}f}"
    return texte.replace(".", ",")


def reduction(noeuds, reference):
    if reference is None:
        return "-"
    return virgule(100 * (1 - noeuds / reference), 1)


def construire_tableau(lignes, profondeurs):
    tableau = []
    for p in profondeurs:
        completes = positions_completes(lignes, p)
        base_minimax = moyenne(lignes, p, "minimax", completes, "noeuds")
        base_alpha = moyenne(lignes, p, "alpha_beta", completes, "noeuds")
        for nom, etiquette, couleur in CONFIGS:
            noeuds = moyenne(lignes, p, nom, completes, "noeuds")
            if noeuds is None:
                continue
            temps = moyenne(lignes, p, nom, completes, "temps_s")
            contre_alpha = "-"
            if nom == "alpha_beta_tri" or nom == "final":
                contre_alpha = reduction(noeuds, base_alpha)
            tableau.append([p, len(completes), etiquette, virgule(noeuds, 0),
                            virgule(temps, 2), reduction(noeuds, base_minimax),
                            contre_alpha])
    return tableau


def ecrire_tableau(tableau):
    titres = ["Profondeur", "n", "Variante", "Noeuds", "Temps (s)",
              "Evites vs minimax (%)", "Evites vs alpha-beta (%)"]

    # Version CSV (s'ouvre dans Excel)
    chemin = os.path.join(DOSSIER_RESULTATS, "figure1_tableau.csv")
    with open(chemin, "w", newline="", encoding="utf-8-sig") as fichier:
        ecrivain = csv.writer(fichier, delimiter=";")
        ecrivain.writerow(titres)
        for ligne in tableau:
            ecrivain.writerow(ligne)

    # Version LaTeX (à copier dans le rapport)
    chemin = os.path.join(DOSSIER_RESULTATS, "figure1_tableau.tex")
    with open(chemin, "w", encoding="utf-8") as fichier:
        fichier.write("\\begin{tabular}{cclrrrr}\n\\hline\n")
        fichier.write("Prof. & $n$ & Variante & Nœuds & Temps (s) & "
                      "vs minimax (\\%) & vs $\\alpha$-$\\beta$ (\\%) \\\\\n\\hline\n")
        for ligne in tableau:
            textes = []
            for valeur in ligne:
                textes.append(str(valeur))
            fichier.write(" & ".join(textes) + " \\\\\n")
        fichier.write("\\hline\n\\end{tabular}\n")

    # Affichage dans le terminal
    print()
    print(" | ".join(titres))
    for ligne in tableau:
        textes = []
        for valeur in ligne:
            textes.append(str(valeur))
        print(" | ".join(textes))


def main():
    lignes = lire_resultats()

    profondeurs = []
    for ligne in lignes:
        p = int(ligne["profondeur"])
        if p not in profondeurs and len(positions_completes(lignes, p)) > 0:
            profondeurs.append(p)
    profondeurs.sort()

    if len(profondeurs) == 0:
        print("Aucune position complète pour le moment.")
        return

    # Taille pensée pour une demi-largeur de page LaTeX (2 figures côte à côte)
    plt.rcParams.update({"font.size": 8})
    figure, axe = plt.subplots(figsize=(3.4, 2.7))

    largeur = 0.19

    for k in range(len(CONFIGS)):
        nom, etiquette, couleur = CONFIGS[k]
        positions_x = []
        hauteurs = []
        for i in range(len(profondeurs)):
            p = profondeurs[i]
            completes = positions_completes(lignes, p)
            x = i + (k - 1.5) * (largeur + 0.015)
            valeur = moyenne(lignes, p, nom, completes, "noeuds")
            if valeur is None:
                axe.text(x, 13, "non mesuré", rotation=90, ha="center",
                         va="bottom", fontsize=6, color="#666666")
            else:
                positions_x.append(x)
                hauteurs.append(valeur)
        axe.bar(positions_x, hauteurs, largeur, label=etiquette, color=couleur)

    etiquettes_x = []
    for p in profondeurs:
        etiquettes_x.append(str(p) + "\n(n = " + str(len(positions_completes(lignes, p))) + ")")

    axe.set_xticks(range(len(profondeurs)))
    axe.set_xticklabels(etiquettes_x)
    axe.set_xlabel("Profondeur de recherche")
    axe.set_ylabel("Noeuds visités (moyenne, échelle log)")
    axe.set_yscale("log")
    axe.set_ylim(bottom=10)
    axe.grid(axis="y", color="#e5e5e5", linewidth=0.6)
    axe.set_axisbelow(True)
    axe.spines["top"].set_visible(False)
    axe.spines["right"].set_visible(False)
    axe.legend(loc="lower center", bbox_to_anchor=(0.45, 1.0), ncol=2,
               frameon=False, fontsize=7)

    figure.tight_layout()
    figure.savefig(os.path.join(DOSSIER_RESULTATS, "figure1.pdf"))
    figure.savefig(os.path.join(DOSSIER_RESULTATS, "figure1.png"), dpi=300)

    ecrire_tableau(construire_tableau(lignes, profondeurs))

    for p in profondeurs:
        completes = positions_completes(lignes, p)
        trouve = moyenne(lignes, p, "final", completes, "cache_trouve")
        print("\nProfondeur", p, "- cache du tour précédent trouvé :",
              round(100 * trouve), "% | actions à la racine :",
              round(moyenne(lignes, p, "final", completes, "actions_filtrees")),
              "avec ton filtre, contre",
              round(moyenne(lignes, p, "final", completes, "actions_legales")),
              "légales")


if __name__ == "__main__":
    main()
