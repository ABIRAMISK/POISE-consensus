import random
from hashlib import sha256

class ChameleonHasher:
    def __init__(self):
        # In a real Ph.D. implementation, we use prime field p and generator g
        # Standard: SECP256k1 parameters or similar prime curves
        self.p = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
        self.g = 2 

    def generate_trapdoor(self):
        """Generates the secret key (x) and public key (h)"""
        x = random.getrandbits(256) % self.p
        h = pow(self.g, x, self.p)
        return x, h

    def calculate_hash(self, message, h, r):
        """CH = (g^m * h^r) mod p"""
        m = int(sha256(message.encode()).hexdigest(), 16)
        ch = (pow(self.g, m, self.p) * pow(h, r, self.p)) % self.p
        return ch

    def find_collision(self, x, m_old, r_old, m_new):
        """Calculates new randomness r' so that CH_old == CH_new"""
        # r' = r_old + (m_old - m_new) * x^-1 mod q
        # For simplicity in this implementation, we use the property:
        # m_old + x*r_old = m_new + x*r_new
        m_o = int(sha256(m_old.encode()).hexdigest(), 16)
        m_n = int(sha256(m_new.encode()).hexdigest(), 16)
        
        # Calculate r_new = (m_o - m_n + x*r_old) * x_inv (simplified logic)
        diff = (m_o - m_n)
        r_new = (r_old + diff * pow(x, -1, self.p - 1)) % (self.p - 1)
        return r_new

if __name__ == "__main__":
    ch = ChameleonHasher()
    x, h = ch.generate_trapdoor()
    
    m1, r1 = "Patient_Data_V1", 12345
    hash1 = ch.calculate_hash(m1, h, r1)
    
    print(f"Original Hash: {hash1}")
    
    # REDACTION: Changing the message but keeping the hash!
    m2 = "Patient_Data_REDACTED"
    r2 = ch.find_collision(x, m1, r1, m2)
    hash2 = ch.calculate_hash(m2, h, r2)
    
    print(f"Redacted Hash: {hash2}")
    print(f"Integrity Check: {hash1 == hash2}") # Must be True