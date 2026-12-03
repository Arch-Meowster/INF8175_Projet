"""
Banc d'essai pour la figure 1 : efficacité de la recherche.

On prend des positions tirées de parties enregistrées (fichiers JSON) et on
lance la recherche sur CHAQUE position avec 4 variantes. Ton fichier
mymeowmeow.py n'est jamais modifié.

Utilisation (depuis le dossier analyse), une commande par profondeur :
    python banc_essai.py 2      -> profondeur 2, 10 positions
    python banc_essai.py 3      -> profondeur 3, 10 positions
    python banc_essai.py 4      -> profondeur 4, 5 positions (long)
    python banc_essai.py 5      -> profondeur 5, 3 positions, sans "minimax" (long)
    python banc_essai.py 4 2    -> le 2e nombre change le nombre de positions
"""

import os
import sys
import json
import csv
import time
import subprocess

# L'ordre des murs dans ton "set" change à chaque lancement de Python, ce qui
# fait varier le nombre de noeuds. On fixe cet ordre en relançant le script
# avec PYTHONHASHSEED = 0 : les résultats sont alors reproductibles.
if __name__ == "__main__" and os.environ.get("PYTHONHASHSEED") != "0":
    os.environ["PYTHONHASHSEED"] = "0"
    sys.exit(subprocess.call([sys.executable] + sys.argv))

# Dossier "analyse" et dossier du jeu (le dossier juste au-dessus)
DOSSIER_ICI = os.path.dirname(os.path.abspath(__file__))
DOSSIER_JEU = os.path.dirname(DOSSIER_ICI)
sys.path.append(DOSSIER_JEU)

import mymeowmeow as agent   # <- change ce nom si ton fichier s'appelle autrement
from game_state_quoridor import GameStateQuoridor

DOSSIER_PARTIES = os.path.join(DOSSIER_ICI, "parties")
DOSSIER_RESULTATS = os.path.join(DOSSIER_ICI, "resultats")

NB_POSITIONS = 10   # positions choisies dans tes parties

# Plus la profondeur est grande, moins on mesure de positions
NB_PAR_PROFONDEUR = {2: 10, 3: 10, 4: 5, 5: 3}

# Ordre de traitement : milieu, fin, début, ... Ainsi les 3 positions de la
# profondeur 5 font aussi partie des 5 de la profondeur 4 et des 10 autres.
ORDRE = [4, 7, 1, 9, 0, 5, 2, 8, 3, 6]

# Au-delà, le minimax sans élagage prendrait des heures par position
PROFONDEUR_MAX_MINIMAX = 4

# (nom, élagage alpha-bêta, tri avec le cache, table de transposition)
CONFIGS = [
    ("minimax",        False, False, False),
    ("alpha_beta",     True,  False, False),
    ("alpha_beta_tri", True,  True,  False),
    ("final",          True,  True,  True),
]


# ---------------------------------------------------------------------------
# Interrupteurs : on agit sur ton code de l'extérieur
# ---------------------------------------------------------------------------

minimax_original = agent.minimax   # on garde une copie de TA fonction
compteur_noeuds = 0
elagage_actif = True


def minimax_compte(self, state, my_player, alpha, beta, depth, inverse, player,
                   remaining_time, time_start, start, max_depth, cache_etats):
    global compteur_noeuds
    compteur_noeuds = compteur_noeuds + 1

    # Sans élagage : chaque noeud reçoit une fenêtre complète, donc la
    # condition "beta <= alpha" de ton code n'est jamais vraie.
    if elagage_actif == False:
        alpha = -1000
        beta = 1000

    return minimax_original(self, state, my_player, alpha, beta, depth, inverse,
                            player, remaining_time, time_start, start,
                            max_depth, cache_etats)


# Ton minimax s'appelle lui-même par son nom "minimax" : en remplaçant ce nom,
# tous les appels récursifs passent par notre compteur.
agent.minimax = minimax_compte


class SousTableVide(dict):
    # Un dictionnaire qui refuse de garder ce qu'on lui donne
    def __setitem__(self, cle, valeur):
        pass


class TableDesactivee(dict):
    # Remplace self._flat_cache : chaque sous-table créée reste toujours vide
    def __setitem__(self, cle, valeur):
        dict.__setitem__(self, cle, SousTableVide())


# ---------------------------------------------------------------------------
# Une recherche
# ---------------------------------------------------------------------------

def chercher(position, profondeur, elagage, table, cache_precedent):
    global compteur_noeuds
    global elagage_actif

    compteur_noeuds = 0
    elagage_actif = elagage

    joueur = agent.MyPlayer("W")
    if table == False:
        joueur._flat_cache = TableDesactivee()

    if position.active_player.id == position.players[0].id:
        inverse = 1
    else:
        inverse = -1

    debut = time.perf_counter()
    # Le très grand temps restant (1e9) garantit que les murs restent permis
    valeur, action, cache = agent.minimax(
        joueur, position, True, -1000, 1000, profondeur, inverse,
        position.active_player.id, 1e9, debut, False, profondeur,
        cache_precedent)
    duree = time.perf_counter() - debut

    return valeur, compteur_noeuds, duree, cache


# ---------------------------------------------------------------------------
# Lecture des positions
# ---------------------------------------------------------------------------

def lire_positions():
    # Chaque élément : (position au tour d'avant, position mesurée,
    #                   nom du fichier, numéro de l'étape mesurée)
    paires = []

    for nom_fichier in sorted(os.listdir(DOSSIER_PARTIES)):
        if not nom_fichier.endswith(".json"):
            continue

        with open(os.path.join(DOSSIER_PARTIES, nom_fichier)) as fichier:
            partie = json.load(fichier)
        etapes = partie["steps"]

        # Avant l'étape 6, ton agent ne considère pas les murs
        for i in range(6, len(etapes) - 2):
            avant = GameStateQuoridor.from_json(etapes[i])
            apres = GameStateQuoridor.from_json(etapes[i + 2])

            if avant.is_done() or apres.is_done():
                continue
            if apres.rep.remaining_walls[apres.active_player.id] == 0:
                continue

            paires.append((avant, apres, nom_fichier, i + 2))

    if len(paires) <= NB_POSITIONS:
        return paires

    # On choisit des positions réparties du début à la fin
    choisies = []
    pas = len(paires) / NB_POSITIONS
    for k in range(NB_POSITIONS):
        choisies.append(paires[int(k * pas)])
    return choisies


# ---------------------------------------------------------------------------
# Programme principal
# ---------------------------------------------------------------------------

def main():
    if len(sys.argv) < 2:
        print("Il faut donner la profondeur, par exemple : python banc_essai.py 2")
        return
    profondeur = int(sys.argv[1])

    nb_positions = NB_POSITIONS
    if profondeur in NB_PAR_PROFONDEUR:
        nb_positions = NB_PAR_PROFONDEUR[profondeur]
    if len(sys.argv) >= 3:
        nb_positions = int(sys.argv[2])

    paires = lire_positions()
    if len(paires) == 0:
        print("Aucune position : mets au moins un JSON de partie dans", DOSSIER_PARTIES)
        return

    os.makedirs(DOSSIER_RESULTATS, exist_ok=True)
    chemin_csv = os.path.join(DOSSIER_RESULTATS, "figure1_prof" + str(profondeur) + ".csv")

    with open(chemin_csv, "w", newline="") as fichier:
        ecrivain = csv.writer(fichier)
        ecrivain.writerow(["profondeur", "position", "config", "noeuds", "temps_s",
                           "valeur", "cache_trouve", "actions_filtrees",
                           "actions_legales", "fichier", "etape"])

        numeros = []
        for numero in ORDRE:
            if numero < len(paires) and len(numeros) < nb_positions:
                numeros.append(numero)

        for rang in range(len(numeros)):
            numero = numeros[rang]
            avant, apres, nom_partie, etape = paires[numero]

            # Pour comparer : combien d'actions avec et sans ton filtre de murs
            filtrees = len(agent.gen_actions_utiles(
                apres, apres.active_player.id, 1e9, time.perf_counter(), False))
            legales = 0
            for action in apres.generate_possible_stateless_actions():
                legales = legales + 1

            valeurs = []

            for nom, elagage, tri, table in CONFIGS:
                if nom == "minimax" and profondeur > PROFONDEUR_MAX_MINIMAX:
                    continue

                cache_precedent = None
                cache_trouve = 0

                if tri:
                    # On rejoue le tour d'avant pour remplir le cache (non compté)
                    resultat = chercher(avant, profondeur, elagage, table, None)
                    cache = resultat[3]
                    if cache.get(apres) is not None:
                        cache_precedent = cache[apres][0]
                        cache_trouve = 1

                valeur, noeuds, duree, _ = chercher(apres, profondeur, elagage,
                                                    table, cache_precedent)
                valeurs.append(valeur)

                ecrivain.writerow([profondeur, numero, nom, noeuds, round(duree, 4),
                                   valeur, cache_trouve, filtrees, legales,
                                   nom_partie, etape])
                fichier.flush()   # sauvegarde tout de suite, au cas où on arrête

                print("position", rang + 1, "/", len(numeros), "|", nom,
                      "| noeuds:", noeuds, "| temps:", round(duree, 2), "s",
                      "| valeur:", valeur, flush=True)

            # Vérification : les variantes devraient trouver la même valeur
            for valeur in valeurs:
                if valeur != valeurs[0]:
                    print("  ATTENTION : valeurs différentes :", valeurs)
                    break

    print("Résultats écrits dans", chemin_csv)


if __name__ == "__main__":
    main()
