"""Offsets ديال Free Fire Max — build 2.136.1 (Global, arm64)."""
BUILD = "ffmax_2_136_1"
VERSION = "2.136.1"
ABI = "arm64-v8a"

SO = "libil2cpp.so"

# slot ديال COW.GameFacade فـ.data
GAMEFACADE = 0x20011A9B

# Il2CppClass
SF = 0xB8
SF_MG = 0x8
CLS_NAME = 0x10
CLS_NS = 0x18

# COW.Match
MG_MATCH = 0x90
MATCH_LOCAL = 0x60
MATCH_LOCAL_B = 0x680

# COW.Player
NAME = 0x518
UID = 0x60
TEAM = 0x4B4
DEAD = 0x7C
CACHED = 0x10
ROOT_TF = 0x58

# Attributes
ATTRS = 0x7F0
ATTR_OWNER = 0x20
ATTR_DICT = 0x28
ATTR_KEY = 0x8
ATTR_VAL = 0xC
ATTR_STRIDE = 0x10
HP_KEY = 1
HP_MAX = 200.0
MAX_DIST = 400.0

# Dictionary<int, T>
DICT_ENTRIES = 0x18
DICT_COUNT = 0x20
DICT_DATA = 0x20
DICT_STRIDE = 0x18
DICT_VAL = 0x10
DICTS = [0xE8, 0xF0, 0x120, 0x128, 0x130, 0x158]

# List<T>
LIST_ITEMS = 0x10
LIST_SIZE = 0x18
ARR_DATA = 0x20

# Transform
MATRIX = 0x2A8
NODE_TF = 0x10
TF_POS = 0x90

# Il2CppString
STR_LEN = 0x10
STR_CHARS = 0x14

# عظام: 13 node + Transform خام فـ0x788 (0x790..0x7B8 محجوزين)
BONE_OFFS = [0x720 + 8 * i for i in range(13)] + [0x788]
