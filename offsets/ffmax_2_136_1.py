"""FF MAX 2.136.1 (2019118645) · arm64-v8a.

كل offset هنا مأخوذ من dump.cs + script.json ديال هاد الـbuild بالضبط.
مع كل تحديث ديال اللعبة: ملف جديد، ما تمسش هادا.

[RT] = بنية runtime ديال il2cpp · [D] = حقل من الـdump · [N] = ناتيف Unity
"""

BUILD = "2.136.1"
VERSION = 2019118645
ABI = "arm64-v8a"
SO = "libil2cpp.so"

# --- سلسلة static ([RT]/[D]) ---
GAMEFACADE = 0xAACF380      # [TI] slot ديال COW.GameFacade فـ.data
SF = 0xB8                   # [RT] Il2CppClass.static_fields
SF_MG = 0x8                 # [D] GameFacade.CurrentMatchGame
MG_MATCH = 0x90             # [D] BaseGame.m_Match

# --- اللاعب المحلي ---
MATCH_LOCAL = 0xD8          # [D] Match.LocalPlayer
MATCH_LOCAL_B = 0x680       # [D] بديل (PlayerRef ديال الكاميرا)

# --- Player ---
UID = 0x60                  # [D] Entity.UniqueID (uint)
CACHED = 0x10               # [RT] Object.m_CachedPtr
DEAD = 0x7C                 # [D] Attackable.IsDead (bool)
NAME = 0x518                # [D] OriginalNickName (Il2CppString*)
TEAM = 0x4B4                # [D] TeamModeID (uint)
ROOT_TF = 0x58              # [D] Entity.CachedTransform
ATTRS = 0x7F0               # [D] PlayerAttributes*
ATTR_DICT = 0x28            # [D] Dictionary<int,float>
ATTR_OWNER = 0x20           # [D] Player* ديال المالك

# --- هيكل ---
# 0x720..0x780 = نودات، 0x788 = Transform خام (بلا NODE_TF)،
# و 0x790..0x7B8 محجوزين (كيتخطاو بـ okp فـbone_positions).
BONE_OFFS = [0x720 + 8 * i for i in range(13)] + [0x788]
NODE_TF = 0x10              # [D] ITransformNode.transform
TF_POS = 0x90               # [N] ناتيف Transform -> worldPosition (Vector3)

# --- كاميرا ---
CAMMGR = 0xE0               # [D] Match.m_CameraControllerManager
CCM_CAM = 0x20              # [D] CameraControllerManager.Camera*
CCM_CAM_B = 0x28            # [D] بديل
CAM_MAT = 0x100             # [N] مصفوفة العرض (ناتيف)

# --- مجموعات اللاعبين (كلها مرشحات، كنستعملو كاملين ونفلترو) ---
DICTS = (0x128, 0x130, 0x140, 0x150, 0x148, 0x5E8, 0x5F0)
LISTS = (0x158, 0x160, 0x580)

# --- runtime ---
DICT_ENTRIES = 0x18
DICT_COUNT = 0x20
DICT_DATA = 0x20
DICT_STRIDE = 0x18
DICT_VAL = 0x10
LIST_ITEMS = 0x10
LIST_SIZE = 0x18
ARR_DATA = 0x20
STR_LEN = 0x10
STR_CHARS = 0x14
ATTR_STRIDE = 0x10
ATTR_KEY = 0x8
ATTR_VAL = 0xC

# --- بعد الـprobe: بدّل هادا بالـkey الحقيقي ديال الـHP ---
HP_KEY = 1
