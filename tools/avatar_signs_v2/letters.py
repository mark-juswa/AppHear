"""ASL alphabet specs (right hand) for the resident avatar.

Each letter: finger joint angles (mcp, pip[, dip[, spread[, roll]]]) in degrees, a thumb tip target in the
hand frame (+X thumb side, +Y along the fingers, +Z out of the palm; metres; may be a function of the finger
joint positions), and the hand orientation in world space (finger direction, palm direction; the avatar faces
+Z, its right side is -X). References: Lifeprint ASL alphabet (lifeprint.com/asl101/fingerspelling/abc.htm).
"""
import numpy as np

# world vectors (avatar faces +Z, right side -X)
UP = (-0.12, 1.0, 0.08)          # fingers up, leaning slightly out to the signer's right
PALM_FWD = (0.18, 0.0, 1.0)      # palm toward the viewer, slightly turned to the midline
PALM_SIDE = (0.9, 0.0, 0.45)     # palm to the signer's left (C, O, X: viewer sees the shape from the side)
WRIST = (-0.200, 1.315, 0.245)   # fingerspelling place: in front of the right shoulder, below the chin

FIST = (80, 98, 58)
CURL3 = (78, 96, 55)


def mid(*names):
    return lambda p: np.mean([p[n] for n in names], axis=0)


def at(name, off):
    return lambda p: p[name] + np.asarray(off)


R = 'RightHand'
LETTERS = {
    # A: fist, thumb straight up against the side of the index finger
    'A': dict(f={'Index': FIST, 'Middle': FIST, 'Ring': FIST, 'Pinky': FIST},
              thumb=at(R + 'Index2', (0.020, -0.004, -0.012))),
    # B: flat hand, fingers together and straight up, thumb folded across the palm
    'B': dict(f={'Index': (2, 3, 2, 0), 'Middle': (2, 3, 2, 0), 'Ring': (2, 3, 2, 0), 'Pinky': (3, 4, 2, 0)},
              thumb=(-0.006, 0.080, 0.032)),
    # C: curved fingers and thumb form a C, palm to the side
    'C': dict(f={'Index': (32, 38, 22, 0), 'Middle': (32, 40, 22), 'Ring': (34, 40, 22), 'Pinky': (36, 40, 22, -2)},
              thumb=at(R + 'Index4', (0.006, -0.058, 0.012)), palm=PALM_SIDE),
    # D: index up; middle, ring, pinky curve to meet the thumb tip
    'D': dict(f={'Index': (0, 2, 1), 'Middle': (48, 72, 40), 'Ring': (52, 70, 40), 'Pinky': (56, 66, 36)},
              thumb=mid(R + 'Middle4', R + 'Ring4')),
    # E: fingers bent, tips resting on the thumb which lies across the palm
    'E': dict(f={'Index': (32, 100, 78), 'Middle': (32, 100, 78), 'Ring': (34, 100, 78), 'Pinky': (36, 98, 76)},
              thumb=(-0.006, 0.083, 0.034)),
    # F: index and thumb tips touch (circle); middle, ring, pinky up and spread
    'F': dict(f={'Index': (44, 62, 34, 2), 'Middle': (2, 3, 2, 0), 'Ring': (2, 3, 2, -7), 'Pinky': (3, 4, 2, -14)},
              thumb=at(R + 'Index4', (0.004, -0.002, 0.008))),
    # G: index and thumb parallel, pointing to the signer's left; palm toward the signer
    'G': dict(f={'Index': (0, 2, 1), 'Middle': FIST, 'Ring': FIST, 'Pinky': FIST},
              thumb=(0.036, 0.122, 0.026), dir=(1.0, 0.08, 0.2), palm=(0.0, -0.15, -1.0),
              wrist=(-0.250, 1.355, 0.240)),
    # H: index and middle together, pointing to the signer's left; palm toward the signer
    'H': dict(f={'Index': (0, 2, 1, -2), 'Middle': (0, 2, 1, 2), 'Ring': FIST, 'Pinky': FIST},
              thumb=at(R + 'Ring3', (0.006, 0.006, 0.020)), dir=(1.0, 0.08, 0.2), palm=(0.0, -0.15, -1.0),
              wrist=(-0.250, 1.355, 0.240)),
    # I: little finger up, others closed, thumb across the fingers
    'I': dict(f={'Index': FIST, 'Middle': FIST, 'Ring': FIST, 'Pinky': (0, 2, 1, -4)},
              thumb=at(R + 'Middle3', (0.004, 0.012, 0.022))),
    # K: index up, middle angled forward, thumb tip touching the middle finger between them
    'K': dict(f={'Index': (0, 2, 1, 4), 'Middle': (42, 4, 2, -4), 'Ring': FIST, 'Pinky': FIST},
              thumb=at(R + 'Middle2', (0.010, 0.004, 0.012))),
    # L: index up, thumb out to the side (right angle)
    'L': dict(f={'Index': (0, 2, 1, 2), 'Middle': FIST, 'Ring': FIST, 'Pinky': FIST},
              thumb=(0.104, 0.062, 0.022)),
    # M: index, middle, ring draped over the thumb; thumb tip between ring and little finger
    'M': dict(f={'Index': (70, 84, 40, -2), 'Middle': (70, 84, 40), 'Ring': (70, 84, 40), 'Pinky': FIST},
              thumb=(-0.030, 0.108, 0.045)),
    # N: index and middle over the thumb; thumb tip between middle and ring
    'N': dict(f={'Index': (70, 84, 40, -2), 'Middle': (70, 84, 40), 'Ring': CURL3, 'Pinky': FIST},
              thumb=(-0.008, 0.112, 0.047)),
    # O: all fingertips meet the thumb tip, palm to the side
    'O': dict(f={'Index': (46, 58, 32), 'Middle': (48, 58, 32), 'Ring': (50, 58, 32), 'Pinky': (52, 58, 32)},
              thumb=mid(R + 'Index4', R + 'Middle4'), palm=PALM_SIDE),
    # P: K handshape pointing down
    'P': dict(f={'Index': (0, 2, 1, 4), 'Middle': (42, 4, 2, -4), 'Ring': FIST, 'Pinky': FIST},
              thumb=at(R + 'Middle2', (0.010, 0.004, 0.012)), dir=(0.12, -0.42, 0.9), palm=(0.15, -0.9, -0.4),
              wrist=(-0.205, 1.305, 0.290), pole=(-0.3, -0.6, -0.75)),
    # Q: G handshape pointing down
    'Q': dict(f={'Index': (0, 2, 1), 'Middle': FIST, 'Ring': FIST, 'Pinky': FIST},
              thumb=(0.036, 0.122, 0.026), dir=(0.2, -0.72, 0.62), palm=(0.1, -0.35, -0.9),
              wrist=(-0.205, 1.320, 0.290), pole=(-0.3, -0.6, -0.75)),
    # R: index and middle crossed (middle over the index), thumb holds ring and little finger
    'R': dict(f={'Index': (0, 2, 1, -6, 8), 'Middle': (6, 3, 2, 14, -10), 'Ring': FIST, 'Pinky': FIST},
              thumb=at(R + 'Ring3', (0.006, 0.006, 0.020))),
    # S: fist, thumb across the front of the fingers
    'S': dict(f={'Index': FIST, 'Middle': FIST, 'Ring': FIST, 'Pinky': FIST},
              thumb=at(R + 'Middle3', (0.010, 0.012, 0.016))),
    # T: thumb tucked between index and middle, index bent over it
    'T': dict(f={'Index': (62, 92, 48), 'Middle': FIST, 'Ring': FIST, 'Pinky': FIST},
              thumb=(0.014, 0.112, 0.047)),
    # U: index and middle up together, thumb holds ring and little finger
    'U': dict(f={'Index': (0, 2, 1, -2), 'Middle': (0, 2, 1, 2), 'Ring': FIST, 'Pinky': FIST},
              thumb=at(R + 'Ring3', (0.006, 0.006, 0.020))),
    # V: index and middle up and apart
    'V': dict(f={'Index': (0, 2, 1, 10), 'Middle': (0, 2, 1, -9), 'Ring': FIST, 'Pinky': FIST},
              thumb=at(R + 'Ring3', (0.006, 0.006, 0.020))),
    # W: index, middle, ring up and apart; thumb tip holds the little finger
    'W': dict(f={'Index': (0, 2, 1, 10), 'Middle': (0, 2, 1, 0), 'Ring': (0, 2, 1, -10), 'Pinky': (70, 90, 55)},
              thumb=at(R + 'Pinky4', (0.006, 0.0, 0.006))),
    # X: index hooked, others closed, palm to the side
    'X': dict(f={'Index': (12, 92, 58), 'Middle': FIST, 'Ring': FIST, 'Pinky': FIST},
              thumb=at(R + 'Middle3', (0.010, 0.010, 0.022)), palm=(0.7, 0.0, 0.7)),
    # Y: thumb and little finger out, others closed
    'Y': dict(f={'Index': FIST, 'Middle': FIST, 'Ring': FIST, 'Pinky': (0, 2, 1, -14)},
              thumb=(0.100, 0.066, 0.024)),
}
# J = I that traces a J with the little finger; Z = index traces a Z (see motion paths in clips.py)
LETTERS['J'] = dict(LETTERS['I'])
LETTERS['Z'] = dict(f={'Index': (0, 2, 1), 'Middle': FIST, 'Ring': FIST, 'Pinky': FIST},
                    thumb=at(R + 'Middle3', (0.010, 0.012, 0.022)), dir=(0.05, 0.55, 0.85), palm=(0.35, -0.85, 0.35),
                    wrist=(-0.185, 1.300, 0.250))
assert sorted(LETTERS) == [chr(c) for c in range(ord('A'), ord('Z') + 1)]
