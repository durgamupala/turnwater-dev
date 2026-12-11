# The Information engine (25 November 2026): the base of all computing in Veyra. A bit is one yes-or-no answer;
# Shannon (1948) showed how many bits a message really carries (its entropy), how far it can be squeezed (the source
# coding theorem) and how fast it can cross a noisy line without error (channel capacity). Boole's algebra of true
# and false gives the logic gates; binary numbers let gates do arithmetic; error-correcting codes (Hamming 1950) let
# a message survive noise. Everything here is exact mathematics, so the tests check it against hand-worked answers.
# Plain Python with no Blender. Gates are open data (GATES): a new kind of gate is a new row.
import heapq, itertools, math, random

# ---------------------------------------------------------------- bits and entropy (Shannon 1948)
def bits_for(choices):
  """Bits needed to pick one of `choices` equally likely things: log2 n (a fraction means codes must round up)."""
  return math.log2(choices)


def questions_needed(n):
  """Yes-or-no questions a careful guesser needs, at worst, to find one number from 1 to n: halve the range each
  time (binary search). Equals ceil(log2 n): the bit made concrete."""
  asked = 0
  while n > 1:   # each answer halves what is left; at worst the answer is in the bigger half
    n = (n + 1) // 2; asked += 1
  return asked


def entropy(probs):
  """Shannon entropy H = -sum p log2 p, in bits per symbol. 1 bit for a fair coin, 0 for a certain result."""
  return -sum(p * math.log2(p) for p in probs if p > 0)


def entropy_of(message):
  """Entropy per symbol of a message, from how often each symbol appears in it."""
  n = len(message)
  counts = {}
  for s in message: counts[s] = counts.get(s, 0) + 1
  return entropy([c / n for c in counts.values()])


def binary_entropy(p):
  return entropy([p, 1 - p])


def mutual_information(joint):
  """I(X;Y) in bits from a joint table {(x, y): p}: how much knowing one tells about the other."""
  px, py = {}, {}
  for (x, y), p in joint.items():
    px[x] = px.get(x, 0) + p; py[y] = py.get(y, 0) + p
  return sum(p * math.log2(p / (px[x] * py[y])) for (x, y), p in joint.items() if p > 0)


def bsc_capacity(p):
  """Capacity of a binary symmetric channel that flips each bit with probability p: C = 1 - H(p) bits per use."""
  return 1 - binary_entropy(p)


# ---------------------------------------------------------------- squeezing a message (Huffman 1952)
def huffman(message):
  """A shortest prefix code for the symbols of a message (Huffman's method): the two rarest symbols are joined
  again and again. Returns {symbol: code}. The average length lies between H and H + 1 bits (Shannon's theorem)."""
  counts = {}
  for s in message: counts[s] = counts.get(s, 0) + 1
  if len(counts) == 1: return {next(iter(counts)): '0'}
  tick = itertools.count()
  heap = [(c, next(tick), {s: ''}) for s, c in counts.items()]
  heapq.heapify(heap)
  while len(heap) > 1:
    c1, _, a = heapq.heappop(heap); c2, _, b = heapq.heappop(heap)
    merged = {s: '0' + code for s, code in a.items()}
    merged.update({s: '1' + code for s, code in b.items()})
    heapq.heappush(heap, (c1 + c2, next(tick), merged))
  return heap[0][2]


def average_code_length(message, code):
  return sum(len(code[s]) for s in message) / len(message)


# ---------------------------------------------------------------- Boolean logic and gates (Boole 1854)
# Every gate is data: its name, how many inputs, and its truth rule on 0 and 1.
GATES = {
  'not': (1, lambda a: 1 - a),
  'and': (2, lambda a, b: a & b),
  'or': (2, lambda a, b: a | b),
  'nand': (2, lambda a, b: 1 - (a & b)),
  'nor': (2, lambda a, b: 1 - (a | b)),
  'xor': (2, lambda a, b: a ^ b),
  'xnor': (2, lambda a, b: 1 - (a ^ b)),
}


def gate(name, *inputs):
  n, f = GATES[name]
  if len(inputs) != n: raise ValueError(f'{name} takes {n} inputs')
  return f(*inputs)


def truth_table(fn, n_inputs):
  """Every row of a function of n bits: [(inputs, output), ...], inputs counting up in binary."""
  rows = []
  for bits in itertools.product((0, 1), repeat=n_inputs):
    out = fn(*bits)
    rows.append((bits, out))
  return rows


def evaluate(expr, env):
  """A Boolean expression written as nested tuples, ('and', 'a', ('not', 'b')), or a name, or 0/1."""
  if isinstance(expr, int): return expr
  if isinstance(expr, str): return env[expr]
  op, *args = expr
  return gate(op, *(evaluate(a, env) for a in args))


def equivalent(f, g, n_inputs):
  """Two functions agree on every input: how De Morgan's laws and every logic design are proved (by exhaustion)."""
  return all(f(*b) == g(*b) for b in itertools.product((0, 1), repeat=n_inputs))


# ---------------------------------------------------------------- binary numbers and arithmetic
def to_bits(n, width):
  """A whole number as `width` bits, least significant first; negative numbers in two's complement."""
  n &= (1 << width) - 1
  return [(n >> i) & 1 for i in range(width)]


def from_bits(bits, signed=False):
  v = sum(b << i for i, b in enumerate(bits))
  if signed and bits and bits[-1]: v -= 1 << len(bits)
  return v


def half_adder(a, b):
  """Sum and carry of two bits, from an XOR and an AND."""
  return gate('xor', a, b), gate('and', a, b)


def full_adder(a, b, cin):
  """Sum and carry of three bits, from two half adders and an OR."""
  s1, c1 = half_adder(a, b)
  s, c2 = half_adder(s1, cin)
  return s, gate('or', c1, c2)


def ripple_add(xs, ys, cin=0):
  """Add two numbers of equal width bit by bit, the carry rippling up. Returns (sum bits, carry out, gate count)."""
  out, c = [], cin
  for a, b in zip(xs, ys):
    s, c = full_adder(a, b, c); out.append(s)
  return out, c, 5 * len(xs)   # each full adder is two XOR, two AND and one OR gate


def add(x, y, width=8):
  """x + y as an 8-bit (or `width`-bit) machine would do it: wraps round, and says whether it overflowed."""
  s, c, _ = ripple_add(to_bits(x, width), to_bits(y, width))
  return from_bits(s), bool(c)


def subtract(x, y, width=8):
  """x - y by two's complement: invert y's bits and add one (the carry in)."""
  s, c, _ = ripple_add(to_bits(x, width), [1 - b for b in to_bits(y, width)], cin=1)
  return from_bits(s, signed=True)


def multiply(x, y, width=8):
  """Long multiplication in binary: shift and add, as a pupil does on paper."""
  acc = 0
  for i, b in enumerate(to_bits(y, width)):
    if b: acc = add(acc, (x << i) & ((1 << (2 * width)) - 1), 2 * width)[0]
  return acc


# ---------------------------------------------------------------- error-correcting codes
def parity_bit(bits):
  return sum(bits) % 2


def repetition_error(copies, p):
  """Chance a bit sent `copies` times (an odd number) through a channel that flips each copy with probability p is
  still wrong after a majority vote: the sum of binomial terms for more than half the copies flipped."""
  k = copies // 2 + 1
  return sum(math.comb(copies, j) * p ** j * (1 - p) ** (copies - j) for j in range(k, copies + 1))


def hamming74_encode(d):
  """Hamming (7,4): four data bits gain three parity bits so any single flipped bit can be found and fixed.
  Positions 1..7 hold p1 p2 d1 p3 d2 d3 d4; each parity bit checks the positions whose number has its bit set."""
  d1, d2, d3, d4 = d
  p1 = d1 ^ d2 ^ d4; p2 = d1 ^ d3 ^ d4; p3 = d2 ^ d3 ^ d4
  return [p1, p2, d1, p3, d2, d3, d4]


def hamming74_decode(c):
  """Returns (data bits, position fixed or 0). The syndrome spells the bad position in binary."""
  c = list(c)
  s1 = c[0] ^ c[2] ^ c[4] ^ c[6]; s2 = c[1] ^ c[2] ^ c[5] ^ c[6]; s3 = c[3] ^ c[4] ^ c[5] ^ c[6]
  pos = s1 + 2 * s2 + 4 * s3
  if pos: c[pos - 1] ^= 1
  return [c[2], c[4], c[5], c[6]], pos


def noisy_channel(bits, p, rng):
  return [b ^ (rng.random() < p) for b in bits]


def send(bits, p, code='none', seed=0):
  """Send a message through a noisy line with a chosen code; returns bits wrong at the far end and the rate used
  (data bits per bit sent). The trade every engineer makes: more protection costs more bits."""
  rng = random.Random(seed)
  if code == 'none':
    got = noisy_channel(bits, p, rng); rate = 1.0
  elif code.startswith('repeat'):
    n = int(code[6:] or 3); got = []
    for b in bits:
      r = noisy_channel([b] * n, p, rng); got.append(int(sum(r) > n // 2))
    rate = 1 / n
  elif code == 'hamming74':
    got = []
    padded = bits + [0] * (-len(bits) % 4)
    for i in range(0, len(padded), 4):
      got += hamming74_decode(noisy_channel(hamming74_encode(padded[i:i + 4]), p, rng))[0]
    got = got[:len(bits)]; rate = 4 / 7
  else:
    raise ValueError(code)
  return {'errors': sum(a != b for a, b in zip(bits, got)), 'rate': rate, 'capacity': bsc_capacity(p)}


if __name__ == '__main__':
  print('fair coin', entropy([0.5, 0.5]), 'questions for 100:', questions_needed(100))
  msg = 'the quick brown fox jumps over the lazy dog'
  code = huffman(msg)
  print('entropy', round(entropy_of(msg), 3), 'huffman', round(average_code_length(msg, code), 3))
  print('13 + 7 =', add(13, 7), ' 5 - 9 =', subtract(5, 9), ' 12 x 11 =', multiply(12, 11))
  data = [random.Random(1).randint(0, 1) for _ in range(4000)]
  for c in ('none', 'repeat3', 'hamming74'): print(c, send(data, 0.02, c))
