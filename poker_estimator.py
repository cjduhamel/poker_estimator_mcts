"""
    Author: C.J. DuHamel
    This is an estimator for Texas Hold'em poker using Monte Carlo Tree Search.
"""

from collections import Counter
import math
import random

DEBUG = False

ranks = range(2, 15)  # 2-10, J(11), Q(12), K(13), A(14)
suits = 'CDHS'
possible_hands = ['High Card', 'One Pair', 'Two Pair', 'Three of a Kind', 'Straight',
                 'Flush', 'Full House', 'Four of a Kind', 'Straight Flush']

def debug_print(string):
    """
        Prints the string if debugging is enabled.
    """
    if DEBUG:
        print(string)

class Card:
    def __init__(self, rank, suit):
        self.rank = rank
        self.suit = suit

    def __repr__(self):
        return f"{self.rank}{self.suit}"
    
    def __eq__(self, other):
        if isinstance(other, Card):
            return self.rank == other.rank and self.suit == other.suit
        return False
    
    def __lt__(self, other):
        if isinstance(other, Card):
            return (self.rank, self.suit) < (other.rank, other.suit)
        return NotImplemented
    
    def __hash__(self):
        return hash((self.rank, self.suit))
        
    
class Deck:
    def __init__(self):
        self.cards = [Card(rank, suit) for rank in ranks for suit in suits]
    
    def shuffle(self):
        random.shuffle(self.cards)
    
    def deal(self, num_cards, excluded_cards = None):
        """
            Deals a specified number of cards from the deck, excluding any specified cards.
            (Implemented this way to prevent storing of the deck as part of the state)
        """
        if excluded_cards is None:
            excluded_cards = []
        dealt_cards = []
        for card in self.cards:
            if card not in excluded_cards and len(dealt_cards) < num_cards:
                dealt_cards.append(card)
        return dealt_cards
    
class Node:
    def __init__(self, state, parent=None):
        self.state = state  # The state of the game at this node
        self.parent = parent  # The parent node
        self.children = []  # The children nodes
        self.wins = 0  # Number of wins from this node
        self.visits = 0  # Number of visits to this node

    def add_child(self, child_state):
        child_node = Node(child_state, parent=self)
        self.children.append(child_node)
        return child_node
    
    def ucb1(self):
        c = math.sqrt(2)
        if self.parent is None:
            return float('inf')
        if self.visits == 0:
            return float('inf')
        return self.wins / self.visits + c * math.sqrt(math.log(self.parent.visits) / self.visits)

    def __repr__(self):
        return f"Node(state={self.state}, wins={self.wins}, visits={self.visits})"


def break_ties(hand1, hand2):
    """
        Breaks ties between two poker hands based on the makeup of the 5 card hand.
        Takes as input specifically the 5 cards that make up the hand, not the full hand.

        Cases where this ties will be considered in the main loop (the kicker cards)

        Returns 1 if hand1 wins, 2 if hand2 wins, 0 if it's a tie.
    """

    hand1_ranks = Counter(card.rank for card in hand1)
    hand2_ranks = Counter(card.rank for card in hand2)

    # Compare the highest rank first
    for rank in sorted(ranks, reverse=True):
        if hand1_ranks[rank] > hand2_ranks[rank]:
            return 1
        elif hand1_ranks[rank] < hand2_ranks[rank]:
            return 2

    # If all ranks are equal, it's a tie
    return 0
    

def cards_by_suit(hand):

    card_suits = {}
    for card in hand:
        if card.suit not in card_suits:
            card_suits[card.suit] = []
        card_suits[card.suit].append(card)
    return card_suits

def cards_by_rank(hand):
    card_ranks = {}
    for card in hand:
        if card.rank not in card_ranks:
            card_ranks[card.rank] = []
        card_ranks[card.rank].append(card)
    return card_ranks
        
 
def is_flush(hand):
    """
        Checks if the hand is a flush.
        
        Returns True if the hand is a flush, False otherwise.
        Also returns the 5 cards that make up the flush if it exists.
    """
    card_suits = cards_by_suit(hand)
    for suit, cards in card_suits.items():
        if len(cards) >= 5:
            return True, sorted(cards)[:5]
        
    return False, None


def is_straight(hand):
    """
        Checks if the hand is a straight.
        
        Returns True if the hand is a straight, False otherwise.
        Also returns the 5 cards that make up the straight if it exists.
    """
     # Convert ranks to their index values
    last_rank = None
    num_sequential = 0;
    for i in range(len(hand)):
        if num_sequential >= 5:
            return True, hand[i - 5:i]
        elif last_rank is None or hand[i].rank == last_rank + 1:
            num_sequential += 1
        elif hand[i].rank != last_rank:
            num_sequential = 1
        last_rank = hand[i].rank


    # Special case for Ace-low straight (A, 2, 3, 4, 5)
    if set(['A', '2', '3', '4', '5']).issubset(card.rank for card in hand):
        return True, [Card('5', 'C'), Card('4', 'C'), Card('3', 'C'), Card('2', 'C'), Card('A', 'C')]
    
    return False, None

def is_pair(hand):
    """
        Checks if the hand contains a pair.
        
        Returns True if the hand contains a pair, False otherwise.
        Also returns the pair if it exists.
    """
    card_ranks = cards_by_rank(hand)
    for rank, cards in card_ranks.items():
        if len(cards) == 2:
            return True, cards
    return False, None

def is_two_pair(hand):
    """
        Checks if the hand contains two pairs.
        
        Returns True if the hand contains two pairs, False otherwise.
    """
    card_ranks = cards_by_rank(hand)
    pair_count = 0
    pair_cards = []
    for rank, cards in card_ranks.items():
        if len(cards) == 2:
            pair_count += 1
            pair_cards.append(cards)
            if pair_count >= 2:
                return True, cards
    return False, None

def is_three_of_a_kind(hand):
    """
        Checks if the hand contains three of a kind.
        
        Returns True if the hand contains three of a kind, False otherwise.
    """
    card_ranks = cards_by_rank(hand)

    for rank, cards in card_ranks.items():
        if len(cards) == 3:
            return True, cards
    return False, None

def is_four_of_a_kind(hand):
    """
        Checks if the hand contains four of a kind.
        
        Returns True if the hand contains four of a kind, False otherwise.
    """
    card_ranks = cards_by_rank(hand)
    for rank, cards in card_ranks.items():
        if len(cards) == 4:
            return True, cards
    return False, None

def is_full_house(hand):
    """
        Checks if the hand contains a full house.
        
        Returns True if the hand contains a full house, False otherwise.

        Returns the cards that make up the full house if it exists.

    """
    three, three_cards = is_three_of_a_kind(hand)
    two, two_cards = is_pair(hand)
    if (two and three) and three_cards and two_cards:
        # Ensure that the three of a kind and pair are not the same rank
        if three_cards[0].rank != two_cards[0].rank:
            return True, three_cards + two_cards
    
    return False, None

def is_straight_flush(hand):
    """
        Checks if the hand is a straight flush.
        
        Returns True if the hand is a straight flush, False otherwise.
    """

    flush, flush_cards = is_flush(hand)
    straight, straight_cards = is_straight(hand)

    if flush and straight and straight_cards and flush_cards:
        if sorted(straight_cards) == sorted(flush_cards[:5]):
            return True, straight_cards
    return False, None

hand_funs = [(is_straight_flush, 8, 'Straight Flush'),
             (is_four_of_a_kind, 7, 'Four of a Kind'),
             (is_full_house, 6, 'Full House'),
             (is_flush, 5, 'Flush'),
             (is_straight, 4, 'Straight'),
             (is_three_of_a_kind, 3, 'Three of a Kind'),
             (is_two_pair, 2, 'Two Pair'),
             (is_pair, 1, 'One Pair')]


def det_winner(hand1, hand2, community_cards):
    """
        Determines the winner between two poker hands.

        returns 1 if hand1 wins, 2 if hand2 wins, 0 if it's a tie.
    """

    hand1_combined = hand1 + community_cards
    hand2_combined = hand2 + community_cards

    hand1_rank = None
    hand2_rank = None
    hand1_cards = None
    hand2_cards = None

    debug_print("Evaluating hands:")
    debug_print(f"Hand 1: {hand1_combined}")
    debug_print(f"Hand 2: {hand2_combined}")
    for fun, rank, name in hand_funs:
        debug_print(f"Checking for {possible_hands[rank]}...")
        hand1_has, hand1_has_cards = fun(hand1_combined)
        hand2_has, hand2_has_cards = fun(hand2_combined)

        if hand1_rank is None and hand1_has:
            hand1_rank = rank
            hand1_cards = hand1_has_cards
            debug_print(f"Hand 1 has {name}: {hand1_has_cards}")
        if hand2_rank is None and hand2_has:
            hand2_rank = rank
            hand2_cards = hand2_has_cards
            debug_print(f"Hand 2 has {name}: {hand2_has_cards}")

    if hand1_rank is None and hand2_rank is None:
        # If neither hand has a rank, compare high cards
        debug_print("Neither hand has a rank, comparing high cards...")
        return break_ties(hand1_combined, hand2_combined)
    elif hand1_rank is not None and hand2_rank is not None:
        if hand1_rank > hand2_rank:
            return 1
        elif hand1_rank < hand2_rank:
            return 2
        else:
            # If both hands have the same rank, break ties based on the cards
            debug_print(f"Both hands have the same rank: {possible_hands[hand1_rank]}")
            tie = break_ties(hand1_cards, hand2_cards)
            if tie == 0:
                debug_print("It's a tie, breaking ties based on the cards...")
                return break_ties(hand1, hand2)
            else:
                return tie
            
    elif hand1_rank is not None:
        return 1
    else:
        return 2
    

def rollout(state):
    # Fill in missing cards to reach 9 (2+2+5)
    missing = 9 - len(state)

    deck = Deck()
    deck.shuffle()
    cards = deck.deal(missing, excluded_cards=state)
    
    full_state = state.copy() + cards

    p1 = full_state[0:2]
    p2 = full_state[2:4]
    board = full_state[4:]

    result = det_winner(p1, p2, board)
    return 0 if result == 2 else 1 # Only count wins or ties for player 1

def expand_node(node, level, num_children=1000):
    """
        Expands the node by adding children nodes based on the current state.
        Each child node represents a possible state after a rollout.
    """
    deck = Deck()
    deck.shuffle()
    for _ in range(num_children):
        if level == 1: # opponent's hole cards
            new_cards = deck.deal(2, excluded_cards=node.state)
        elif level == 2: # flop
            new_cards = deck.deal(3, excluded_cards=node.state)
        elif level == 3: # turn
            new_cards = deck.deal(1, excluded_cards=node.state)
        elif level == 4: # river
            new_cards = deck.deal(1, excluded_cards=node.state)
        else:
            raise ValueError("Invalid level for expansion")
        
        new_state = node.state + new_cards
        child_node = node.add_child(new_state)
        child_node.visits = 0
        child_node.wins = 0
        child_node.state = new_state

def mcts(root, iterations=1000):
    """
        Performs Monte Carlo Tree Search on the given root node.
        The search will expand the tree, simulate rollouts, and backpropagate results.
    """
    for _ in range(iterations):
        node = root
        level = 1  # Start at level 1 (opponent's hole cards)
        
        # Selection phase
        while node.children:
            node = max(node.children, key=lambda n: n.ucb1())
            level += 1
        
        # Expansion phase
        expand_node(node, level)
        
        result = -1
        # Simulation phase
        child = random.choice(node.children) if node.children else node
        result = rollout(child.state)
        child.wins += result
        child.visits += 1
        
        # Backpropagation phase
        while node is not None:
            node.wins += result
            node.visits += 1
            node = node.parent

    
    return root.wins / root.visits if root.visits > 0 else 0  # Return the average win rate of the root node


print("MCTS Poker Estimator Ready")
deck = Deck()
deck.shuffle()
hole1 = deck.deal(2)  # Example hole cards for player 1
root = Node(state=hole1)
print("Starting MCTS...")
win_rate = mcts(root, iterations=1000)
print(f"Estimated win rate for player 1 with hole cards {hole1}: {win_rate:.2f}")
print("MCTS Poker Estimator Finished")  