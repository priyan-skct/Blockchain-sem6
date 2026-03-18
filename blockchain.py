"""
blockchain.py - A simplified blockchain implementation for educational purposes.
Demonstrates: Block creation, hashing, Proof-of-Work, chain validation,
and a basic simulated peer-to-peer network.
"""

import hashlib
import json
import time
from datetime import datetime


# ==============================================================================
# BLOCK CLASS
# Represents a single block in the blockchain.
# ==============================================================================

class Block:
    """
    A single block in the blockchain.
    
    Each block stores:
        - index         : Position in the chain (0 = genesis block)
        - timestamp     : When the block was created
        - transactions  : List of transaction records
        - previous_hash : Hash of the preceding block (links the chain)
        - nonce         : Number used once — adjusted during mining
        - hash          : This block's own hash (computed after mining)
    """

    def __init__(self, index, transactions, previous_hash, nonce=0):
        self.index = index
        self.timestamp = str(datetime.now())
        self.transactions = transactions
        self.previous_hash = previous_hash
        self.nonce = nonce
        self.hash = self.compute_hash()

    def compute_hash(self):
        """
        Produces a SHA-256 hash of the block's contents.
        Any change to the block's data will produce a completely different hash.
        """
        block_string = json.dumps({
            "index": self.index,
            "timestamp": self.timestamp,
            "transactions": self.transactions,
            "previous_hash": self.previous_hash,
            "nonce": self.nonce
        }, sort_keys=True)
        return hashlib.sha256(block_string.encode()).hexdigest()

    def __repr__(self):
        return (
            f"\n{'='*60}\n"
            f"  Block #{self.index}\n"
            f"{'='*60}\n"
            f"  Timestamp    : {self.timestamp}\n"
            f"  Transactions : {json.dumps(self.transactions, indent=4)}\n"
            f"  Prev. Hash   : {self.previous_hash}\n"
            f"  Nonce        : {self.nonce}\n"
            f"  Hash         : {self.hash}\n"
        )


# ==============================================================================
# BLOCKCHAIN CLASS
# Manages the chain of blocks, a pending transaction pool,
# mining, and validation.
# ==============================================================================

class Blockchain:
    """
    The core blockchain object.

    Attributes:
        difficulty     : How many leading zeros the hash must start with (PoW).
        chain          : Ordered list of confirmed Block objects.
        pending_txns   : Pool of transactions waiting to be mined into a block.
    """

    # Proof-of-Work difficulty (2 = hash must start with "00").
    # Increase for harder mining, decrease for faster demos.
    DIFFICULTY = 2

    def __init__(self):
        self.difficulty = self.DIFFICULTY
        self.chain = []
        self.pending_txns = []
        self._create_genesis_block()

    # ------------------------------------------------------------------
    # Genesis Block
    # ------------------------------------------------------------------

    def _create_genesis_block(self):
        """Creates the very first block (Block #0). It has no real transactions."""
        genesis = Block(
            index=0,
            transactions=[{"info": "Genesis Block — the origin of the chain"}],
            previous_hash="0" * 64
        )
        self.chain.append(genesis)
        print(f"[Blockchain] Genesis block created.  Hash: {genesis.hash[:20]}...")

    # ------------------------------------------------------------------
    # Transaction Handling
    # ------------------------------------------------------------------

    def add_transaction(self, sender, receiver, amount):
        """
        Adds a new transaction to the pending pool.
        Transactions wait here until the next block is mined.

        Args:
            sender   (str)   : Who is sending (e.g. "Alice")
            receiver (str)   : Who is receiving (e.g. "Bob")
            amount   (float) : Value being transferred

        Returns:
            int : Index of the next block that will include this transaction.
        """
        if not sender or not receiver:
            raise ValueError("Sender and receiver cannot be empty.")
        if amount <= 0:
            raise ValueError("Transaction amount must be positive.")

        txn = {
            "sender": sender,
            "receiver": receiver,
            "amount": amount,
            "timestamp": str(datetime.now())
        }
        self.pending_txns.append(txn)
        next_index = len(self.chain)
        print(f"[Transaction] Queued: {sender} -> {receiver} : {amount}  "
              f"(will be in Block #{next_index})")
        return next_index

    # ------------------------------------------------------------------
    # Proof-of-Work Mining
    # ------------------------------------------------------------------

    def mine_pending_transactions(self, miner_address="Miner"):
        """
        Mines all pending transactions into a new block using Proof-of-Work.

        Steps:
            1. Add a special 'mining reward' transaction.
            2. Create a candidate block.
            3. Increment nonce until the hash meets the difficulty target.
            4. Append the valid block to the chain.

        Args:
            miner_address (str): Name/address of the miner earning the reward.

        Returns:
            Block : The newly mined block.
        """
        if not self.pending_txns:
            print("[Mining] No pending transactions to mine.")
            return None

        # Reward the miner
        self.pending_txns.append({
            "sender": "SYSTEM",
            "receiver": miner_address,
            "amount": 1.0,
            "timestamp": str(datetime.now()),
            "note": "Mining reward"
        })

        last_block = self.chain[-1]
        new_block = Block(
            index=len(self.chain),
            transactions=self.pending_txns.copy(),
            previous_hash=last_block.hash
        )

        print(f"\n[Mining] Starting Proof-of-Work for Block #{new_block.index} "
              f"(difficulty = {self.difficulty})...")

        start_time = time.time()
        new_block = self._proof_of_work(new_block)
        elapsed = time.time() - start_time

        self.chain.append(new_block)
        self.pending_txns = []   # Clear the pool

        print(f"[Mining] Block #{new_block.index} mined in {elapsed:.3f}s  "
              f"Nonce: {new_block.nonce}  Hash: {new_block.hash[:20]}...")
        return new_block

    def _proof_of_work(self, block):
        """
        Repeatedly re-hashes the block (incrementing nonce) until the hash
        starts with the required number of leading zeros.

        This is the 'work' — it is computationally expensive to find,
        but trivially cheap to verify.
        """
        target = "0" * self.difficulty
        block.nonce = 0
        block.hash = block.compute_hash()

        while not block.hash.startswith(target):
            block.nonce += 1
            block.hash = block.compute_hash()

        return block

    # ------------------------------------------------------------------
    # Chain Validation
    # ------------------------------------------------------------------

    def is_chain_valid(self):
        """
        Validates every block in the chain.

        Checks:
            1. Each block's stored hash matches a fresh re-computation.
            2. Each block's previous_hash matches the actual hash of the prior block.
            3. Each block (except genesis) satisfies Proof-of-Work.

        Returns:
            bool : True if the chain is intact, False if tampering is detected.
        """
        for i in range(1, len(self.chain)):
            current = self.chain[i]
            previous = self.chain[i - 1]

            # Re-compute and compare
            if current.hash != current.compute_hash():
                print(f"[Validation] FAIL — Block #{current.index} hash is invalid "
                      f"(data may have been tampered with).")
                return False

            # Link check
            if current.previous_hash != previous.hash:
                print(f"[Validation] FAIL — Block #{current.index} is not linked to "
                      f"Block #{previous.index}.")
                return False

            # PoW check
            if not current.hash.startswith("0" * self.difficulty):
                print(f"[Validation] FAIL — Block #{current.index} does not meet "
                      f"Proof-of-Work requirement.")
                return False

        print("[Validation] SUCCESS — The blockchain is valid and untampered.")
        return True

    # ------------------------------------------------------------------
    # Display
    # ------------------------------------------------------------------

    def print_chain(self):
        """Prints every block in the chain."""
        print("\n" + "=" * 60)
        print("  FULL BLOCKCHAIN")
        print("=" * 60)
        for block in self.chain:
            print(block)

    def get_balance(self, address):
        """
        Calculates the balance of an address by scanning all transactions.

        Args:
            address (str): The name / wallet address to look up.

        Returns:
            float : Net balance (received minus sent).
        """
        balance = 0.0
        for block in self.chain:
            for txn in block.transactions:
                if txn.get("receiver") == address:
                    balance += txn.get("amount", 0)
                if txn.get("sender") == address:
                    balance -= txn.get("amount", 0)
        return balance


# ==============================================================================
# SIMULATED PEER-TO-PEER NETWORK
# A very simple simulation — nodes are just Blockchain instances that can
# broadcast and receive blocks from each other.
# ==============================================================================

class Node:
    """
    Represents one node in the simulated network.

    Each node has its own copy of the blockchain.
    Nodes can broadcast newly mined blocks to a list of peers.
    """

    def __init__(self, name):
        self.name = name
        self.blockchain = Blockchain()
        self.peers = []   # List of other Node objects
        print(f"\n[Node '{self.name}'] Initialized with a fresh blockchain.")

    def connect(self, other_node):
        """Creates a two-way connection between this node and another."""
        if other_node not in self.peers:
            self.peers.append(other_node)
        if self not in other_node.peers:
            other_node.peers.append(self)
        print(f"[Network] '{self.name}' <-> '{other_node.name}' connected.")

    def broadcast_block(self, block):
        """
        Sends a newly mined block to all connected peers.
        Each peer will validate and append it if it is legitimate.
        """
        print(f"\n[Network] '{self.name}' broadcasting Block #{block.index} "
              f"to {len(self.peers)} peer(s)...")
        for peer in self.peers:
            peer.receive_block(block, sender_name=self.name)

    def receive_block(self, block, sender_name="Unknown"):
        """
        Receives a block from a peer.
        A real node would do full validation; here we do a basic check.
        """
        last = self.blockchain.chain[-1]
        if block.previous_hash == last.hash and block.index == last.index + 1:
            self.blockchain.chain.append(block)
            print(f"[Node '{self.name}'] Accepted Block #{block.index} "
                  f"from '{sender_name}'.")
        else:
            print(f"[Node '{self.name}'] Rejected Block #{block.index} "
                  f"from '{sender_name}' — does not extend the current chain.")

    def mine(self, miner_address=None):
        """Mines pending transactions and broadcasts the result."""
        addr = miner_address or self.name
        new_block = self.blockchain.mine_pending_transactions(miner_address=addr)
        if new_block:
            self.broadcast_block(new_block)
        return new_block


# ==============================================================================
# DEMONSTRATION / MAIN ENTRY POINT
# ==============================================================================

def run_demo():
    print("\n" + "#" * 60)
    print("  BLOCKCHAIN DEMO — Medical Records on a Blockchain")
    print("#" * 60)

    # ----------------------------------------------------------------
    # Part 1: Single-Node Blockchain
    # ----------------------------------------------------------------
    print("\n--- Part 1: Basic Blockchain Operations ---\n")

    bc = Blockchain()

    # Add transactions (medical record access events)
    bc.add_transaction("Hospital_A", "Patient_101", 1)         # Record created
    bc.add_transaction("Patient_101", "Dr_Smith", 1)           # Record accessed
    bc.add_transaction("Dr_Smith", "Hospital_B", 1)            # Record transferred

    # Mine Block #1
    bc.mine_pending_transactions(miner_address="Miner_1")

    # Add more transactions
    bc.add_transaction("Hospital_B", "Dr_Jones", 1)
    bc.add_transaction("Dr_Jones", "Lab_Center", 1)

    # Mine Block #2
    bc.mine_pending_transactions(miner_address="Miner_2")

    # Print the full chain
    bc.print_chain()

    # Validate
    print("\n--- Integrity Check ---")
    bc.is_chain_valid()

    # ----------------------------------------------------------------
    # Part 2: Demonstrate Immutability (Tampering Detection)
    # ----------------------------------------------------------------
    print("\n--- Part 2: Tampering Detection ---\n")

    print("Attempting to alter Block #1's transaction data...")
    bc.chain[1].transactions[0]["amount"] = 9999   # Tamper!
    # Note: hash stored in block is now stale — doesn't match new data

    print("Re-running validation after tampering:")
    result = bc.is_chain_valid()
    print(f"Chain valid: {result}")

    # ----------------------------------------------------------------
    # Part 3: Peer-to-Peer Network Simulation
    # ----------------------------------------------------------------
    print("\n--- Part 3: Peer-to-Peer Network Simulation ---\n")

    node_alice = Node("Alice")
    node_bob   = Node("Bob")
    node_carol = Node("Carol")

    # Connect nodes
    node_alice.connect(node_bob)
    node_bob.connect(node_carol)

    # Alice adds transactions and mines
    node_alice.blockchain.add_transaction("Alice", "Bob", 50)
    node_alice.blockchain.add_transaction("Bob", "Carol", 20)
    mined = node_alice.mine(miner_address="Alice")

    # Check all nodes have the same latest block
    print("\n--- Node Chain Lengths After Mining ---")
    for node in [node_alice, node_bob, node_carol]:
        print(f"  Node '{node.name}': {len(node.blockchain.chain)} block(s) "
              f"| Latest hash: {node.blockchain.chain[-1].hash[:20]}...")

    print("\n[Demo Complete] — Review the output above to see the blockchain in action.")


if __name__ == "__main__":
    run_demo()
