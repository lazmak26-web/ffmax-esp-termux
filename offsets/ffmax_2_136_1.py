"""Offsets ديال Free Fire Max — build 2.136.1 (Global, arm64)."""
BUILD = "ffmax_2_136_1"
VERSION = "2.136.1"
ABI = "arm64-v8a"

SO = "libil2cpp.so"

# slot ديال COW.GameFacade فـ.data (vaddr فـالـso، ماشي metadata token)
GAMEFACADE = 0xAACF380
GAMEFACADE_ALT = 0xAAC8218          # GCommon.BaseGame
GAMEFACADE_IS_STARTED = 0x211       # static bool

# Il2CppClass
SF = 0xB8
SF_MG = 0x8
CLS_NAME = 0x10
CLS_NS = 0x18

# COW.GameFacade / GCommon.BaseGame / COW.MatchGame
FACADE_MATCHGAME = 0x8              # static CurrentMatchGame -> MatchGame*
BASEGAME_MATCH = 0x90               # MatchGame.m_Match -> HGLGCJPLLHH
MG_MATCH = BASEGAME_MATCH           # legacy alias

# COW.GamePlay.HGLGCJPLLHH (mgr)
MATCH_LOCAL = 0xD8                  # HGLGCJPLLHH local Player*
MATCH_LOCAL_B = 0x680               # Player* (camera target)
MATCH_CAMERAMGR = 0xE0              # CameraControllerManager*
MATCH_ENTITYDICT = 0xC8
MATCH_ENTITYDICT_L = 0xD0

# Camera chain
CCM_CAMERA_A = 0x20
CAMERA_INTPTR = 0x10
CAMERA_MATRIX = 0x100               # native Camera worldToCameraMatrix

# COW.GamePlay.Player
NAME = 0x518
UID = 0x60
TEAM = 0x4B4
DEAD = 0x7C
CACHED = 0x10
ROOT_TF = 0x788                     # Player_RootTF (Transform*)
ROOT_TF2 = 0xB90

# Attributes (PlayerAttributes at Player+0x7F0)
ATTRS = 0x7F0
ATTR_OWNER = 0x20
ATTR_DICT = 0x28
ATTR_KEY = 0x8
ATTR_VAL = 0xC
ATTR_STRIDE = 0x10
HP_KEY = 1
HP_MAX = 200.0
MAX_DIST = 400.0

# Dictionary<int, float> (attributes)
DICT_ENTRIES = 0x18
DICT_COUNT = 0x20
DICT_DATA = 0x20
DICT_STRIDE = 0x10                  # int key + float value
DICT_VAL = 0xC
DICTS = [0x128, 0x130, 0x140, 0x150, 0x5E8, 0x5F0]

# List<T>
LIST_ITEMS = 0x10
LIST_SIZE = 0x18
ARR_DATA = 0x20

# Transform node
NODE_TF = 0x10
TF_POS = 0x90
ROOT_POS = TF_POS                   # alias

# Il2CppString
STR_LEN = 0x10
STR_CHARS = 0x14

# عظام: 19 ITransformNode (0x720..0x7B8) + Transform مباشر فـ0x788
# 0x788 داخل المجال هو Transform* خام، ماشي node.
BONE_OFFS = [0x720 + 8 * i for i in range(20)]   # 0x720..0x7B8
BONE_DIRECT = {0x788}                            # هاد اللي ماشي node (tf=v)
