"""
Compare différents poids des murs : ton agent final contre ta V5,
une partie en blanc et une partie en noir.
Seul le poids de TON agent change. La V5 garde ses poids et joue toujours
à profondeur 3.
Ton code n'est pas modifié : on change POIDS seulement en mémoire.

Utilisation (depuis le dossier analyse) : poids des murs, puis profondeur
    python tournoi_poids.py 0.5 3
    python tournoi_poids.py 0.5 4
Chaque couple (poids, profondeur) a son propre fichier CSV.

Il faut que partie_temps.py soit dans le même dossier.
"""

import os
import sys
import csv
import time
import subprocess

# Même ordre des murs à chaque lancement (résultats reproductibles)
if __name__ == "__main__" and os.environ.get("PYTHONHASHSEED") != "0":
    os.environ["PYTHONHASHSEED"] = "0"
    sys.exit(subprocess.call([sys.executable] + sys.argv))

# On réutilise les fonctions de la figure 2
import partie_temps
from partie_temps import agent, adversaire
from board_quoridor import BoardQuoridor
from game_state_quoridor import GameStateQuoridor

PROFONDEUR_PAR_DEFAUT = 3
MAX_TOURS = 120     # coups des deux joueurs ensemble


def jouer_partie(couleur, profondeur):
    # Le blanc (premier à jouer) vise la rangée 0, le noir la rangée 8
    if couleur == "blanc":
        moi = agent.MyPlayer("W", goal_row=0, name="agent")
        v5 = adversaire.MyPlayer("B", goal_row=8, name="v5")
        blanc = moi
        noir = v5
    else:
        v5 = adversaire.MyPlayer("W", goal_row=0, name="v5")
        moi = agent.MyPlayer("B", goal_row=8, name="agent")
        blanc = v5
        noir = moi

    plateau = BoardQuoridor(
        {blanc.get_id(): (8, 4), noir.get_id(): (0, 4)}, frozenset(),
        {blanc.get_id(): 10, noir.get_id(): 10})
    etat = GameStateQuoridor({blanc.get_id(): 0, noir.get_id(): 0}, blanc,
                             players=[blanc, noir], rep=plateau, step=0)

    coups = 0
    temps_moi = 0
    resultat = "non terminée"

    for tour in range(MAX_TOURS):
        mon_tour = etat.active_player.id == moi.id

        debut = time.perf_counter()
        if mon_tour:
            action = partie_temps.jouer_profondeur_fixe(
                moi, etat, 900, profondeur)
        else:
            # remaining_time=100 : la V5 joue à profondeur 3
            action = v5.compute_action(etat, remaining_time=100)
        duree = time.perf_counter() - debut

        if not partie_temps.action_legale(etat, action):
            resultat = "action illégale"
            break

        etat = etat.apply_action(action)

        if mon_tour:
            coups = coups + 1
            temps_moi = temps_moi + duree
            print("coup", coups,
                  "| durée:", round(duree, 1),
                  "| mes murs:", etat.rep.remaining_walls[moi.id],
                  "| murs V5:", etat.rep.remaining_walls[v5.id],
                  "| ma distance:", etat._shortest_path(moi),
                  "| distance V5:", etat._shortest_path(v5), flush=True)

        if etat.is_done():
            if etat.scores[moi.id] == 1.0:
                resultat = "victoire"
            else:
                resultat = "défaite"
            break

    return [couleur, resultat, coups, round(temps_moi, 1),
            etat._shortest_path(moi), etat._shortest_path(v5),
            etat.rep.remaining_walls[moi.id],
            etat.rep.remaining_walls[v5.id]]


def main():
    if len(sys.argv) < 2:
        print("Exemple : python tournoi_poids.py 0.5 4")
        return
    poids = float(sys.argv[1])
    agent.POIDS["walls"] = poids

    profondeur = PROFONDEUR_PAR_DEFAUT
    if len(sys.argv) > 2:
        profondeur = int(sys.argv[2])

    os.makedirs(partie_temps.DOSSIER_RESULTATS, exist_ok=True)
    nom = "poids_" + sys.argv[1] + "_prof" + str(profondeur) + ".csv"
    chemin = os.path.join(partie_temps.DOSSIER_RESULTATS, nom)

    couleurs = ["blanc", "noir"]

    with open(chemin, "w", newline="", encoding="utf-8") as fichier:
        ecrivain = csv.writer(fichier, delimiter=";")
        ecrivain.writerow(["poids_murs", "profondeur", "couleur", "resultat",
                           "mes_coups", "mon_temps_s", "ma_distance",
                           "distance_V5", "mes_murs", "murs_V5"])
        for couleur in couleurs:
            print("=== poids", poids, "| profondeur", profondeur, "|",
                  couleur, "===", flush=True)
            ligne = jouer_partie(couleur, profondeur)
            ecrivain.writerow([poids, profondeur] + ligne)
            fichier.flush()
            print(">>>", ligne[1], flush=True)

    print("Écrit dans", chemin)


if __name__ == "__main__":
    main()
