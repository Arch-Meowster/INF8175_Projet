"""
Joue UNE partie : ton agent (noir) contre ta V5 (blanc), et note le temps
restant de ton agent après chacun de ses coups. Ton code n'est pas modifié.

Utilisation (depuis le dossier analyse), un terminal par commande :
    python partie_temps.py 3       -> profondeur 3 toute la partie
    python partie_temps.py 4       -> profondeur 4 toute la partie
    python partie_temps.py 5       -> profondeur 5 toute la partie
    python partie_temps.py final   -> ta vraie gestion du temps (compute_action)

Sous 5 s restantes, les profondeurs fixes passent à 2.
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

DOSSIER_ICI = os.path.dirname(os.path.abspath(__file__))
DOSSIER_JEU = os.path.dirname(DOSSIER_ICI)
DOSSIER_RESULTATS = os.path.join(DOSSIER_ICI, "resultats")
sys.path.append(DOSSIER_JEU)
sys.path.append(os.path.join(DOSSIER_JEU, "Ancienne_version"))

import mymeowmeow as agent          # <- ton code final
from Ancienne_version import my_player_V5 as adversaire   # <- ta V5
from board_quoridor import BoardQuoridor
from game_state_quoridor import GameStateQuoridor

TEMPS_TOTAL = 900       # 15 minutes
MAX_COUPS = 30          # nombre maximal de coups de ton agent
SEUIL_SECOURS = 5       # en secondes


def jouer_profondeur_fixe(joueur, etat, reste, profondeur):
    # Même chose que ton compute_action, mais la profondeur est imposée
    debut = time.perf_counter()
    joueur._flat_cache = {}

    if etat.active_player.id == etat.players[1].id:
        inverse = -1
    else:
        inverse = 1

    ouverture = False
    if etat.get_step() / 2 < 3:
        ouverture = True

    liste_etats = None
    if joueur._cache.get(etat) is not None:
        liste_etats = joueur._cache[etat][0]
    joueur._cache = {}

    valeur, action, cache = agent.minimax(
        joueur, etat, True, -1000, 1000, profondeur, inverse,
        etat.active_player.id, reste, debut, ouverture, profondeur,
        liste_etats)
    joueur._cache = cache
    return action


def action_legale(etat, action):
    for possible in etat.generate_possible_stateless_actions():
        if possible == action:
            return True
    return False


def ecrire(chemin, lignes):
    # On réécrit tout après chaque coup : rien n'est perdu si on arrête
    with open(chemin, "w", newline="", encoding="utf-8") as fichier:
        ecrivain = csv.writer(fichier)
        ecrivain.writerow(["mode", "coup", "temps_restant", "duree",
                           "profondeur", "resultat"])
        for ligne in lignes:
            ecrivain.writerow(ligne)


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ["2", "3", "4", "5", "final"]:
        print("Exemple : python partie_temps.py 4   (ou 3, 5, final)")
        return
    mode = sys.argv[1]

    v5 = adversaire.MyPlayer("W", goal_row=0, name="v5")
    moi = agent.MyPlayer("B", goal_row=8, name="agent")

    plateau = BoardQuoridor(
        {v5.get_id(): (8, 4), moi.get_id(): (0, 4)}, frozenset(),
        {v5.get_id(): 10, moi.get_id(): 10})
    etat = GameStateQuoridor({v5.get_id(): 0, moi.get_id(): 0}, v5,
                             players=[v5, moi], rep=plateau, step=0)

    os.makedirs(DOSSIER_RESULTATS, exist_ok=True)
    chemin = os.path.join(DOSSIER_RESULTATS, "temps_" + mode + ".csv")

    reste_moi = TEMPS_TOTAL
    reste_v5 = TEMPS_TOTAL
    coup = 0
    lignes = [[mode, 0, TEMPS_TOTAL, 0, "", ""]]
    ecrire(chemin, lignes)
    resultat = "arrêt après " + str(MAX_COUPS) + " coups"

    while coup < MAX_COUPS:
        mon_tour = etat.active_player.id == moi.id
        profondeur = ""

        debut = time.perf_counter()
        if mon_tour:
            if mode == "final":
                action = moi.compute_action(etat, remaining_time=reste_moi)
            else:
                profondeur = int(mode)
                if reste_moi < SEUIL_SECOURS:
                    profondeur = 2
                action = jouer_profondeur_fixe(moi, etat, reste_moi, profondeur)
        else:
            # Si la V5 manque de temps, on la laisse finir avec 1 s affichée
            action = v5.compute_action(etat, remaining_time=100)
        duree = time.perf_counter() - debut

        if not action_legale(etat, action):
            resultat = "action illégale"
            print("Action illégale :", action.data)
            break

        etat = etat.apply_action(action)

        if mon_tour:
            coup = coup + 1
            reste_moi = reste_moi - duree
            lignes.append([mode, coup, round(max(reste_moi, 0), 2),
                           round(duree, 2), profondeur, ""])
            ecrire(chemin, lignes)
            print("coup", coup, "| durée:", round(duree, 1), "s | restant:",
                  round(reste_moi, 1), "s", flush=True)
            if reste_moi <= 0:
                resultat = "temps épuisé"
                break
        else:
            reste_v5 = reste_v5 - duree
            print("   V5 a joué en", round(duree, 1), "s", flush=True)

        if etat.is_done():
            if etat.scores[moi.id] == 1.0:
                resultat = "victoire"
            else:
                resultat = "défaite"
            break

    lignes[-1][5] = resultat
    ecrire(chemin, lignes)
    print("Fin :", resultat, "->", chemin)


if __name__ == "__main__":
    main()
