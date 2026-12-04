"""
Code produit dans le cadre du cours INF8175. 
Réalisation d'un agent pour le jeu Quoridor.

Réalisé par:
Jordan Valiquette (2280857)
Philippe Clermont (2290116)
"""

import time
from collections import deque
import actions_quoridor
from seahorse.game.game_state import StatelessAction
from seahorse.game.action import Action
from player_quoridor import PlayerQuoridor
from game_state_quoridor import GameStateQuoridor


#-------------------------------------
# Constantes
# -------------------------------------

H = actions_quoridor.Orientation.HORIZONTAL
V = actions_quoridor.Orientation.VERTICAL

# Le poid pour l'heuristique
POIDS = {"distance": 1, "walls": 2}

# combien de pas du chemin adverse on essaie de bloquer
NB_PAS = 4 


#-------------------------------------
# Heuristique
# -------------------------------------

def evaluer(state, inverse):

    # Donne un score à une position, plus c'est haut, mieux c'est. 
    # On regarde qui est le plus proche de son but et qui a le plus de murs restant. 

    score = 0
    
    if inverse == 1:
        moi = state.players[0]
    else:
        moi = state.players[1]

    adv = state._opponent(moi)

    d_moi = distance_reelle(state, moi)
    d_adv = distance_reelle(state, adv)

    moi_murs = state.rep.remaining_walls[moi.id]
    adv_murs = state.rep.remaining_walls[adv.id]

    heuristique = {
        "distance": d_adv - d_moi,
        "walls": moi_murs - adv_murs
    }

    # Déterminer si c'est le tour du joueur actif
    if state.active_player.id == moi.id:
        mon_tour = True
    else:
        mon_tour = False

    # Détermine si le joueur actif est en position de gagner
    if d_moi < d_adv or (d_moi == d_adv and mon_tour):
        je_gagne = True
    else:
        je_gagne = False

    # Si on gagne et l'adversaire n'a plus de murs pour bloqué, on ajoute un bonus. 
    # Si c'est l'inverse, on ajoute un malus.
     
    if adv_murs == 0 and je_gagne:
        score += 50

    elif moi_murs == 0 and not je_gagne:
        score += -50

    for nom, valeur in heuristique.items():
        score += valeur * POIDS[nom]
        
    return score


def chemin_adversaire(state, joueur):

    # bfs pour trouver le chemin de l'adversaire, utilisé pour générer des murs bloquants
    # state._shortest_path(joueur) ne donne pas le chemin, seulement la distance, donc on fait un bfs pour trouver le chemin exact.

    depart = state.rep.pawn_positions[joueur.id]
    etats = deque([(depart, [depart])])
    visitees = {depart}

    while etats:
        position, chemin = etats.popleft()

        if position[0] == joueur.get_goal_row():
            return chemin

        for voisin in state._reachable_neighbours(position):
            if voisin not in visitees:
                visitees.add(voisin)
                etats.append((voisin, chemin + [voisin]))
    return []

def distance_reelle(state, joueur):
    # Calcule la distance du joueur à la fin en prenant en compte le saut par dessus l'autre
    # pion quand ils sont collées et que c'est au joueur actif de jouer.

    distance = state._shortest_path(joueur)

    if state.active_player.id != joueur.id:
        return distance

    adversaire = state._opponent(joueur)
    r1, c1 = state.rep.pawn_positions[joueur.id]
    r2, c2 = state.rep.pawn_positions[adversaire.id]

    # pion pas collées
    if abs(r1 - r2) + abs(c1 - c2) != 1:
        return distance

    # pion collées
    for action in state._legal_moves():
        nouvel_etat = state.apply_action(action)
        reste = nouvel_etat._shortest_path(joueur)
        if 1 + reste < distance:
            distance = 1 + reste

    return distance



#-------------------------------------
# Génération d'actions utiles
# -------------------------------------


"""
    ***Cette boucle à été partiellement écrite par IA pour réduire l'engorgement de l'écran, la section touchée est ilustrée par des commentaires #***(), à noter 
    que des modifications ont tout de même étées apporter à ces sections.
    
    Cette section proviens d'une boucle de la V2 passant au travers des "legal wall" avec la condition que les murs touchent ou soient a distance de 1 des autres,
    faisant que le nombre ditération venaient rallonger le code donc une version écrite a la main est venue, au lieu de passer par "_legal_moves", vérifier
    les états possibles avec "_is_wall_legal". La version humaine faisant des lignes de codes trop longues et invoquait a plusieurs reprises des méthodes ".append"
    qui étaient inneficace et illisible donc l'ia s'est occupé de générer la même logique sous forme de "set".
"""


def gen_actions_utiles(state, remaining_time, time_start, start):

    # Retourne les actions que le minimax va explorer soit tous les déplacements et les murs qui ont des chances de servir à qulque chose.
    

    time_left = remaining_time - (time.perf_counter() - time_start)
    candidats = set()
    
    mouvements = tuple(state._legal_moves())
    candidats.update
    murs =[]
    #***(

    # S'il reste des murs et s'il reste plus de 2 secondes et qu'on est pas dans l'ouverture
    if state.rep.remaining_walls[state.active_player.id] != 0 and time_left > 2 and start == False: 
        
        victime = state._opponent(state.active_player)
        r, c = state.rep.pawn_positions[victime.id]
        chemin = chemin_adversaire(state, victime)

        # Regarder les murs autour du joueur adverse pour générer des candidats de placement de murs
        for dr, dc in state.DIRECTIONS:
            voisine = (r + dr, c + dc)
            if not (0 <= voisine[0] < state.rep.dimension and 0 <= voisine[1] < state.rep.dimension):
                continue
            for w in state._candidate_blocking_walls((r, c), voisine):
                candidats.add((w.row, w.col, w.orientation))

        # Regarde le chemin de l'adversaire (le nombre de pas de la variable NB_PAS) et génère des candidats de placement de murs pour bloquer le chemin
        for i in range(min(NB_PAS, len(chemin) -1)):
            depart = chemin[i]
            arrivee = chemin[i+1]
            for w in state._candidate_blocking_walls(depart, arrivee):
                candidats.add((w.row, w.col, w.orientation))

        # Regarde les murs déjà placés et génère des candidats de placement de murs autour d'eux pour bloquer le chemin de l'adversaire
        for w in state.rep.walls:
            r, c = w.row, w.col
            if w.orientation == H:
                candidats.update([
                    (r, c - 2, H), (r, c + 2, H), (r-1, c - 2, H), (r-1, c + 2, H),(r+1, c - 2, H), (r+1, c + 2, H),
                    (r, c + 2, V), (r - 2, c + 2, V), (r, c + 1, V),
                    (r - 2, c + 1, V), (r, c, V), (r - 2, c, V),
                ])
            else:
                candidats.update([
                    (r + 2, c, H), (r + 2, c - 2, H), (r + 1, c, H),
                    (r + 1, c - 2, H), (r, c, H), (r, c - 2, H),
                    (r - 2, c, V), (r + 2, c, V),(r - 2, c-1, V), (r + 2, c+1, V),(r - 2, c-1, V), (r + 2, c+1, V), 
                ])

        # On ne garde que les murs qui sont légaux et qui sont dans le plateau de jeu
        Wall = actions_quoridor.Wall

        if len(candidats) != 0:
        
            for r, c, o in candidats:
                
                dim = state.rep.dimension
                            
                if o == V and not (1 <= c <= dim - 1):
                    continue
                if o == H and not (1 <= r <= dim - 1):
                    continue

                wall = Wall(r, c, o)
                if state._is_wall_legal(wall):
                    murs.append(StatelessAction({
                        "type": "vertical" if o == V else "horizontal",
                        "destination": (r, c),
                    }))

    # retourne les murs valides et les mouvements valides
    return mouvements + tuple(murs)


#-------------------------------------
# Minmax
# -------------------------------------


def minimax(self, state, my_player : bool, alpha, beta, depth, inverse, player, remaining_time, time_start, start, max_depth, cache_etats):

    # On regarde si on a un gagnant, si on a atteint la profondeur maximale ou si on peut continuer à explorer les coups possibles.
    if state._goal_reached(state.rep, state.players[0]):
        if inverse == -1:
            return (-100 - depth, None, {})
        else:
            return ( 100 + depth, None, {})

    elif state._goal_reached(state.rep, state.players[1]):
        if inverse == 1:
            return (-100 - depth, None, {})
        else:
            return ( 100 + depth, None, {})


    # On retourne le score de l'heuristique si on a atteint la profondeur maximale.

    elif depth == 0:
        return (evaluer(state, inverse), None, {})

    

    # Sinon on explore les coups possibles et on applique l'algorithme minimax avec élagage alpha-beta.
    else:

        minimum = 1000
        maximum = -1000

        """
            IA générative partiellement utilisée pour écrire le if suivant en gros on match 
            les états du cache avec les actions du gen actions pour ordonner le tout 
            par rapport au score calculé précédement (du cache) 
            soit les actions avec un score désiré passent en premier pour le pruning
        """       
        #(***
        if cache_etats is not None:
            connus = sorted(cache_etats.items(), key=lambda x: x[1][1], reverse=my_player)
            actions_connues = {e[2] for _, e in connus}
            reste = [a for a in gen_actions_utiles(state, remaining_time, time_start, start) if a not in actions_connues]
        else:
            connus = []
            actions_connues = []
            reste = gen_actions_utiles(state, remaining_time, time_start, start)
        
        actions = [(e[2], s) for s, e in connus] + [(a, None) for a in reste]
        #***)
        
        # On va stocker les états visités dans un dictionnaire et dans une liste pour éviter de recalculer les mêmes états plusieurs fois.
        cache_tree = {}
        liste_cache_tree = []

        # On explore les acions possible 
        for action, enfant in actions:
            if enfant is None:                       
                enfant = state.apply_action(action)
                cache_dropper = None
            else:
                cache_dropper = cache_etats.get(enfant)[0]
            wallcount = len(enfant.rep.walls)

            # La clé contient l'état et le joueur dont c'est le tour
            cle = (enfant, enfant.active_player.id)

            if wallcount not in self._flat_cache:
                self._flat_cache[wallcount] = {}

            # Est-ce que cet état a déjà été calculé assez profondément?
            deja_calcule = False
            if cle in self._flat_cache[wallcount]:
                entree = self._flat_cache[wallcount][cle]
                if entree[2] >= depth - 1:
                    deja_calcule = True


            if deja_calcule:
                sous_cache = entree[0]
                impact = entree[1]
            else:
                impact, _, sous_cache = minimax(self, enfant, not my_player, alpha, beta, depth-1, inverse, player, remaining_time, time_start, start, max_depth, cache_dropper)

                # On sauvegarde seulement si la valeur est exacte (pas coupée)
                if alpha < impact and impact < beta:
                    self._flat_cache[wallcount][cle] = (sous_cache, impact, depth - 1)

            if my_player:      
                
                # Cache generation
                if max_depth == depth:
                    liste_cache_tree.extend(sous_cache.items())
                else:
                    liste_cache_tree.append((enfant, (sous_cache, impact, action)))
   
                if maximum < impact:
                    maximum = impact
                    meilleure_action = action
                alpha = max(alpha, impact)
                JoeMama = maximum
                if beta <= alpha:
                    break
            
            else:
                

                if max_depth == depth :
                    liste_cache_tree.extend(sous_cache.items())
                else :
                    liste_cache_tree.append((enfant, (sous_cache, impact, action)))

                if minimum > impact:
                    minimum = impact
                    meilleure_action = action
                beta = min(beta, impact)
                JoeMama = minimum
                if beta <= alpha :
                    break

        
        cache_tree = dict(liste_cache_tree)

        return (JoeMama, meilleure_action, cache_tree)



#-------------------------------------
# Agent
# -------------------------------------


class MyPlayer(PlayerQuoridor):
    """
    Player class for Quoridor game

    Attributes:
        piece_type (str): piece type of the player
    """

    def __init__(self, piece_type: str, goal_row: int=0, name: str = "Meowster", *args, **kwargs) -> None:
        """
        Initialize the PlayerQuoridor instance.

        Args:
            piece_type (str): Type of the player's game piece
            goal_row (int): The row the player wants to reach
            name (str, optional): Name of the player (default is "bob")
        """
        self._cache = {}
        self._flat_cache = {}
        super().__init__(piece_type, goal_row, name)

    
    def compute_action(self, current_state: GameStateQuoridor, remaining_time: float = 15*60, **kwargs) -> Action:
        """
        Use the minimax algorithm to choose the best action based on the heuristic evaluation of game states.

        Args:
            current_state (GameStateQuoridor): The current game state.

        Returns:
            Action: The best action as determined by minimax.
        """
        
        """
        Quantifier la valeur d'un pas comme 1/(dist_restante+nbr_de_mur_adv) et valeur d'un placement de mur minimax rallongement adversaire en calc la valeurde ces pas, donc
        """
        start_time = time.perf_counter()
        self._flat_cache = {}

        # On détermine c'est à quel joueur de jouer
        if current_state.active_player.id == current_state.players[1].id :
            inverse = -1
            player = current_state.players[1].id
        else : 
            inverse = 1
            player = current_state.players[0].id

        # Pendant les 3 premiers tours, on fait juste se déplacer
        start = False
        if current_state.get_step()/2 < 3:
            start = True

        # Si on a déjà calculé cet état au dernier tour, on repart de là
        if self._cache.get(current_state) is not None:
            liste_etats = self._cache[current_state][0]
        else :
            liste_etats = None


        self._cache = {}

        beta = 1000
        alpha = -1000

        # On ajuste la profondeur selon le temps qu'il reste
        # if remaining_time>750:
        #     depth = 4
        # elif remaining_time>650:
        #     depth = 5
        if remaining_time>200:
            depth = 4
        elif remaining_time>50:
            depth = 3
        else:
            depth = 2

        #Minimax

        _, meilleure_action, cache = minimax(self, current_state, True, alpha, beta, depth, inverse, player, remaining_time, start_time, start, depth, liste_etats)
        self._cache = cache


        return meilleure_action

