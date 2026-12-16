#ifndef SR_SEGMENT_LATCH_H
#define SR_SEGMENT_LATCH_H

#include <stdint.h>
#include <string.h>

/*
 * 攻击动画“补位”（segment）规划器。
 *
 * 背景：
 *   镜像幻化会把原技能的每个 coin 映射到目标外观的某个动作组（detail）与
 *   组内片段（clip）。游戏给的原片段编号本身会重复（例如 14:0、14:1、14:1、
 *   14:2），如果直接照搬，同一个技能就会反复播放同一段动画。
 *
 * 目标：
 *   1. 同一个动作内，先把这个外观的“本组”片段按顺序播完；
 *   2. 本组片段不够时，按确定顺序借用其他攻击组的片段，保证连续播放；
 *   3. 全部片段都播过之后才允许循环，且循环起点避开刚播过的片段；
 *   4. 同一个 coin 的重复回调只播放一次，保证每次使用技能的结果一致。
 */

#define SR_VARIETY_COINS 128
#define SR_ANCHOR_TIERS 4 /* 技能档位 0..3，其中 1..3 是真正的技能 */

/* 授权攻击组为 7..16 与 24..34，共 21 组，每组最多 32 个片段。 */
/* 把内部原因标记翻译成中文，仅用于日志；内部比较仍使用英文原值。 */
static const char *sr_segment_why_cn(const char *why)
{
  if (!why) {
    return "无";
  }
  if (!strcmp(why, "anchor")) {
    return "锚点指定";
  }
  if (!strcmp(why, "advance")) {
    return "顺序推进";
  }
  if (!strcmp(why, "fit")) {
    return "时长匹配";
  }
  if (!strcmp(why, "group")) {
    return "组内推进";
  }
  if (!strcmp(why, "donor")) {
    return "借用邻组";
  }
  if (!strcmp(why, "repeat")) {
    return "尾币复读";
  }
  if (!strcmp(why, "cycle")) {
    return "循环播放";
  }
  return "无";
}

#define SR_ATTACK_GROUP_COUNT 21
#define SR_SEGMENT_PLAN_MAX 704 /* 21 * 32 + 32，含锚点组重复计入的余量 */

/* 把 detail 转换成 0..20 的组槽位；不是攻击组时返回 -1。 */
static int sr_attack_group_slot(int detail)
{
  if (detail >= 7 && detail <= 16) {
    return detail - 7;
  }
  if (detail >= 24 && detail <= 34) {
    return detail - 14;
  }
  return -1;
}

/* 把 0..20 的组槽位还原成 detail。 */
static int sr_attack_group_detail(int slot)
{
  return slot < 10 ? 7 + slot : 14 + slot;
}

/*
 * 一次动作的补位状态。
 *
 * plan 中每个元素把 (组, 片段) 压进一个 16 位整数：
 *   高 11 位保存组号，低 5 位保存片段号。
 * pos 记录当前播放到 plan 的哪个位置，仅用于日志定位。
 */
typedef struct {
  void *action; /* 当前动作对象，用于判断是否是新的一次技能 */
  void *viewer; /* 当前观察者，动作过程中可能被替换，仅作记录 */
  void *app;    /* 当前外观实例，切换外观时重新规划 */
  int stage;    /* 内部舞台编号，切换时重新规划 */
  int form;     /* 形态编号，切换时重新规划 */

  int anchor;      /* 锚点组：本次动作第一次 coin 指定的组 */
  /* 规范源组：本次技能首币传来的源 detail。
   * 游戏对同一技能的不同 coin 会给出不同的源 detail（变体动画），
   * 如果每次都按当次 detail 查源时长，时长匹配就会在同一技能内改选片段，
   * 表现为同技能多次施放“动画组微微偏移”。整条技能固定用首币的源组查时长。 */
  int sourceDetail;
  int planLength;  /* 播放清单长度 */
  int builds;      /* 清单重建次数，用于只打印一次诊断日志 */
  int pos;         /* 最近一次选择在清单中的位置 */
  const char *why; /* 本次选择原因：anchor/advance/group/donor/cycle/none */

  uint16_t plan[SR_SEGMENT_PLAN_MAX]; /* 播放清单：(组 << 5) | 片段 */
  uint32_t used[128];                 /* 每个组已播放片段的位图 */

  int lastGroup; /* 上一个播出的组，用于循环时避开紧邻重复 */
  int lastClip;  /* 上一个播出的片段 */

  unsigned char seen[SR_VARIETY_COINS];    /* 该 coin 是否已经分配过片段 */
  unsigned char groups[SR_VARIETY_COINS];  /* 该 coin 最终使用的组 */
  unsigned char indices[SR_VARIETY_COINS]; /* 该 coin 最终使用的片段 */
} SrSegmentLatch;

static void sr_segment_clear(SrSegmentLatch *s)
{
  memset(s, 0, sizeof(*s));
}

/*
 * 判断是否仍是同一次动作。技能在 coin 之间可能替换 viewer，因此 viewer
 * 变化不重建清单；但动作、外观、舞台或形态变化时必须重建，因为片段集合
 * 已经不同，沿用旧清单会选到错误的动作。
 *
 * 返回值：1 表示重新开始（状态已清空），0 表示沿用。
 */
static int sr_segment_scope(SrSegmentLatch *s, void *action, void *viewer,
                            void *app, int stage, int form)
{
  if (s->action == action && s->app == app && s->stage == stage &&
      s->form == form) {
    s->viewer = viewer;
    return 0;
  }

  sr_segment_clear(s);
  s->action = action;
  s->viewer = viewer;
  s->app = app;
  s->stage = stage;
  s->form = form;
  return 1;
}

/* 连线类时间轴（名字带 _Link）不参与普通片段补位。 */
static int sr_ordinary_timeline(const char *name)
{
  if (!name || !*name) {
    return 0;
  }
  return !strstr(name, "_Link") && !strstr(name, "_link") &&
         !strstr(name, "_LINK");
}

/*
 * 攻击时间轴过滤：排除 Reload / Buff / Special 这类非攻击演出。
 *
 * 用下划线分隔的 token 精确匹配，而不是 strstr：
 *   "Yisang_DeadButterfly_Reload_Timeline_2" 中的 Reload 是独立 token；
 *   "LittleBuffe_S1_Timeline_1" / "Sinclair_Buffet_S2_Timeline" 里的
 *   Buffe/Buffet 是角色名的一部分，必须保留为正常技能片段。
 * Duel_Win 等名字不在此列，保持原有行为。
 */
static int sr_attack_name_token(const char *token, size_t length,
                                const char *word)
{
  while (length && *word) {
    char a = *token++;
    char b = *word++;
    if (a >= 'A' && a <= 'Z') {
      a = (char)(a + ('a' - 'A'));
    }
    if (b >= 'A' && b <= 'Z') {
      b = (char)(b + ('a' - 'A'));
    }
    if (a != b) {
      return 0;
    }
    length--;
  }
  return length == 0 && *word == '\0';
}

static int sr_attack_timeline(const char *name)
{
  if (!name || !*name) {
    return 0;
  }
  const char *part = name;
  while (*part) {
    const char *end = strchr(part, '_');
    size_t length = end ? (size_t)(end - part) : strlen(part);
    if (sr_attack_name_token(part, length, "Reload") ||
        sr_attack_name_token(part, length, "Buff") ||
        sr_attack_name_token(part, length, "Special")) {
      return 0;
    }
    if (!end) {
      break;
    }
    part = end + 1;
  }
  return 1;
}

/*
 * 取规范源片段时长。seconds 为逐外观时长表，detail 固定为本次技能首币
 * 的源组，这样后续 coin 的变体 detail 不会改变片段选择顺序。
 * 越界或没有缓存时返回 0，规划器退化为顺序推进。
 */
static double sr_segment_source_seconds(const double seconds[128][32],
                                        int detail, int index)
{
  if (!seconds || detail < 0 || detail >= 128 || index < 0 || index >= 32) {
    return 0;
  }
  return seconds[detail][index];
}

/*
 * 跨施放锚点缓存。
 *
 * 游戏对同一个技能的首币会给出不同的源 detail（动画变体），只靠单次动作
 * 内的规范源组无法保证多次施放的序列一致。这里按“外观 + 技能档位”记住
 * 第一次施放选出的锚点组与规范源组，之后同档位直接复用。
 * 外观变化时整组作废，避免把别的皮肤的组带到当前皮肤。
 */
static void sr_anchor_reset(char look[96], int groupByTier[SR_ANCHOR_TIERS],
                            int sourceByTier[SR_ANCHOR_TIERS])
{
  size_t i;
  look[0] = '\0';
  for (i = 0; i < SR_ANCHOR_TIERS; i++) {
    groupByTier[i] = 0;
    sourceByTier[i] = 0;
  }
}

static int sr_anchor_get(const char look[96],
                         const int groupByTier[SR_ANCHOR_TIERS],
                         const int sourceByTier[SR_ANCHOR_TIERS],
                         const char *want, int tier, int *source)
{
  if (!look || !want || !groupByTier || !sourceByTier || !source ||
      tier < 1 || tier >= SR_ANCHOR_TIERS || strcmp(look, want)) {
    return -1;
  }
  if (groupByTier[tier] <= 0) {
    return -1;
  }
  *source = sourceByTier[tier];
  return groupByTier[tier];
}

static void sr_anchor_set(char look[96], int groupByTier[SR_ANCHOR_TIERS],
                          int sourceByTier[SR_ANCHOR_TIERS], const char *want,
                          int tier, int group, int source)
{
  if (!look || !want || !groupByTier || !sourceByTier ||
      tier < 1 || tier >= SR_ANCHOR_TIERS || group <= 0) {
    return;
  }
  if (strcmp(look, want)) {
    sr_anchor_reset(look, groupByTier, sourceByTier);
    size_t i;
    for (i = 0; want[i] && i < 95; i++) {
      look[i] = want[i];
    }
    look[i] = '\0';
  }
  groupByTier[tier] = group;
  sourceByTier[tier] = source > 0 ? source : 0;
}

static int sr_segment_entry_group(uint16_t entry)
{
  return entry >> 5;
}

static int sr_segment_entry_clip(uint16_t entry)
{
  return entry & 31;
}

/* 组是否可用：片段数量合法且至少有一个普通片段。 */
static int sr_segment_group_usable(int group, const int counts[128],
                                   const uint32_t ordinary[128])
{
  if (!counts || !ordinary || group < 0 || group >= 128) {
    return 0;
  }
  int count = counts[group];
  return count >= 1 && count <= 32 && ordinary[group] != 0;
}

/* 把一个组的普通片段按授权顺序追加到播放清单。 */
static void sr_segment_plan_group(SrSegmentLatch *s, int group,
                                  const int counts[128],
                                  const uint32_t ordinary[128])
{
  if (!sr_segment_group_usable(group, counts, ordinary)) {
    return;
  }

  int count = counts[group];
  for (int clip = 0; clip < count; clip++) {
    if (!(ordinary[group] & (UINT32_C(1) << clip))) {
      continue;
    }
    if (s->planLength >= SR_SEGMENT_PLAN_MAX) {
      return;
    }
    s->plan[s->planLength++] =
        (uint16_t)(((unsigned)group << 5) | (unsigned)clip);
  }
}

/* 组 a 是否应排在组 b 之前：先比与锚点组的距离，再比组号。 */
static int sr_segment_group_before(int a, int b, int anchor)
{
  int distanceA = a > anchor ? a - anchor : anchor - a;
  int distanceB = b > anchor ? b - anchor : anchor - b;
  return distanceA < distanceB || (distanceA == distanceB && a < b);
}

/*
 * 构建（或复用）本次动作的播放清单。
 *
 * 顺序为：
 *   1. 锚点组自身全部普通片段（先播完“套皮对象”自己的动作）；
 *   2. 其余攻击组，按“离锚点组的距离 -> 组号”排序，依次追加。
 * 这样短技能也会连续借用邻近组的片段，而不是原地重复。
 */
static int sr_segment_plan(SrSegmentLatch *s, int anchor,
                           const int counts[128],
                           const uint32_t ordinary[128])
{
  if (!s) {
    return 0;
  }
  if (s->planLength > 0 && s->anchor == anchor) {
    return s->planLength;
  }

  s->planLength = 0;
  s->anchor = anchor;
  s->pos = -1;
  s->lastGroup = 0;
  s->lastClip = 0;
  memset(s->used, 0, sizeof(s->used));

  sr_segment_plan_group(s, anchor, counts, ordinary);

  /* 先收集除锚点组之外的组，再按固定规则插入排序。 */
  int order[SR_ATTACK_GROUP_COUNT];
  int orderCount = 0;
  for (int slot = 0; slot < SR_ATTACK_GROUP_COUNT; slot++) {
    int detail = sr_attack_group_detail(slot);
    if (detail != anchor) {
      order[orderCount++] = detail;
    }
  }
  for (int i = 1; i < orderCount; i++) {
    int detail = order[i];
    int j = i - 1;
    while (j >= 0 && sr_segment_group_before(detail, order[j], anchor)) {
      order[j + 1] = order[j];
      j--;
    }
    order[j + 1] = detail;
  }
  for (int i = 0; i < orderCount; i++) {
    sr_segment_plan_group(s, order[i], counts, ordinary);
  }

  s->builds++;
  return s->planLength;
}

/* 在播放清单中查找指定 (组, 片段)；找不到返回 -1。 */
static int sr_segment_plan_find(const SrSegmentLatch *s, int group, int clip)
{
  for (int i = 0; i < s->planLength; i++) {
    if (sr_segment_entry_group(s->plan[i]) == group &&
        sr_segment_entry_clip(s->plan[i]) == clip) {
      return i;
    }
  }
  return -1;
}

/* 从 start 开始环形查找清单中第一个未播放的片段。 */
static int sr_segment_plan_next(const SrSegmentLatch *s, int start)
{
  if (start < 0) {
    start = 0;
  }
  for (int step = 0; step < s->planLength; step++) {
    int i = (start + step) % s->planLength;
    int group = sr_segment_entry_group(s->plan[i]);
    int clip = sr_segment_entry_clip(s->plan[i]);
    if (!(s->used[group] & (UINT32_C(1) << clip))) {
      return i;
    }
  }
  return -1;
}

/*
 * 在单个组内从 from 开始环形查找未播放的普通片段。
 * 用于“每个 coin 指定不同组”的外观：组内同样需要顺序推进。
 */
static int sr_segment_group_next(const SrSegmentLatch *s, int group, int from,
                                 const int counts[128],
                                 const uint32_t ordinary[128])
{
  int count = counts[group];
  if (count < 1 || count > 32) {
    return -1;
  }

  int begin = from > 0 ? from % count : 0;
  for (int step = 0; step < count; step++) {
    int clip = (begin + step) % count;
    if (!(ordinary[group] & (UINT32_C(1) << clip))) {
      continue;
    }
    if (!(s->used[group] & (UINT32_C(1) << clip))) {
      return clip;
    }
  }
  return -1;
}

/* 返回播放清单中第一个仍有未播放片段的组号；没有则返回 -1。
 * 清单本身按“锚点组 -> 距离最近的组”排列，所以第一个还有余量的组
 * 就是下一步应该借用的组：不能为了凑时长直接跳到更远的组。 */
static int sr_segment_pending_group(const SrSegmentLatch *s)
{
  for (int i = 0; i < s->planLength; i++) {
    int group = sr_segment_entry_group(s->plan[i]);
    int clip = sr_segment_entry_clip(s->plan[i]);
    if (!(s->used[group] & (UINT32_C(1) << clip))) {
      return group;
    }
  }
  return -1;
}

/* 组内最后一个普通（非连线）片段；没有则返回 -1。
 * 保底路径用它，避免把连线/越界片段交给引擎。 */
static int sr_segment_last_ordinary(int group, const int counts[128],
                                    const uint32_t ordinary[128])
{
  if (!counts || !ordinary || group < 0 || group >= 128) {
    return -1;
  }
  int count = counts[group];
  if (count < 1 || count > 32) {
    return -1;
  }
  for (int clip = count - 1; clip >= 0; clip--) {
    if (ordinary[group] & (UINT32_C(1) << clip)) {
      return clip;
    }
  }
  return -1;
}

/* 统计某个组里普通片段的数量，仅用于诊断日志。 */
static int sr_segment_ordinary_count(int group, const uint32_t ordinary[128])
{
  if (!ordinary || group < 0 || group >= 128) {
    return 0;
  }
  uint32_t mask = ordinary[group];
  int count = 0;
  while (mask) {
    mask &= mask - 1;
    count++;
  }
  return count;
}

/*
 * 判断候选片段的时长是否比当前最优更贴合源片段。
 *
 * 目标外观的片段时长差异很大（例如同一组里既有 0.55s 也有 2.05s）。
 * 如果只按序号选，很容易把 0.55s 的片段塞进 1s 以上的动作窗口，
 * 片段播完后角色只能原地停住，看上去就是“动画残缺”。
 *
 * 规则：
 *   1. 与源片段时长的绝对差更小者优先；差距在 0.05s 内视为相同，
 *      避免在几乎等长的片段之间来回抖动；
 *   2. 差距接近时优先选“不短于源片段”的一侧：宁可被下一个 coin
 *      打断（游戏原本也会这样切），也不要提前播完留下空档。
 *
 * 返回值：1 表示 candidate 更优，0 表示保持 current。
 */
static int sr_segment_fit_better(double candidate, double current, double source)
{
  if (candidate <= 0 || current <= 0) {
    return 0;
  }
  double candidateDiff = candidate - source;
  double currentDiff = current - source;
  if (candidateDiff < 0) {
    candidateDiff = -candidateDiff;
  }
  if (currentDiff < 0) {
    currentDiff = -currentDiff;
  }
  if (candidateDiff + 0.05 < currentDiff) {
    return 1;
  }
  if (candidateDiff > currentDiff + 0.05) {
    return 0;
  }
  return candidate >= source && current < source;
}

/*
 * 在单个组内挑选一个未播放的普通片段。
 *
 * 参数：
 *   from         组内环形起点（一般是源片段序号，保留“从指定位置继续”的语义）；
 *   source       源外观这个 coin 的片段时长，<=0 表示没有时长数据；
 *   donor        目标外观的时长表，可能为 NULL；
 *   useDuration  是否启用时长匹配（源时长有效且时长表存在时才为 1）。
 *
 * 没有时长数据时退化为“从 from 起第一个未播放片段”，与旧实现完全一致，
 * 因此不会影响没有缓存时长的新外观。
 */
static int sr_segment_pick_in_group(const SrSegmentLatch *s, int group, int from,
                                    double source, const double donor[128][32],
                                    const int counts[128],
                                    const uint32_t ordinary[128],
                                    int useDuration)
{
  int count = counts[group];
  if (count < 1 || count > 32) {
    return -1;
  }

  int begin = from > 0 ? from % count : 0;
  int first = -1; /* 组内第一个未播放片段，作为时长数据缺失时的保底 */
  int best = -1;
  double bestDuration = 0;

  for (int step = 0; step < count; step++) {
    int clip = (begin + step) % count;
    uint32_t bit = UINT32_C(1) << clip;
    if (!(ordinary[group] & bit) || (s->used[group] & bit)) {
      continue;
    }
    if (first < 0) {
      first = clip;
    }
    if (!useDuration) {
      return clip;
    }
    double duration = donor ? donor[group][clip] : 0;
    if (duration <= 0) {
      continue; /* 没有该片段的时长，不参与比较 */
    }
    if (best < 0) {
      best = clip;
      bestDuration = duration;
      continue;
    }
    if (sr_segment_fit_better(duration, bestDuration, source)) {
      best = clip;
      bestDuration = duration;
    }
  }
  return best >= 0 ? best : first;
}

/*
 * 尾币复读：在本组内选一个可以再次播放的普通片段。
 *
 * 为什么需要它：尾币借用邻近组时，画面会突然从本技能的动作跳到另一个
 * 技能的动作（例如 S2 的末币播 S1），看起来就像角色被换成了别人。
 * 本组已经播完时，尾币宁可复读本组，也不跨组借用。
 *
 * 顺序：
 *   1. 本币请求的片段仍是普通片段时直接沿用它；
 *   2. 否则按时长挑与源片段最接近的一段（有源时长和时长表时）；
 *   3. 都没有时退回组内最后一个普通片段。
 *
 * 与 sr_segment_pick_in_group 不同：这里刻意忽略“已播放”位图，
 * 因为目的就是复读本组。
 */
static int sr_segment_repeat_in_group(int group, int from, double source,
                                      const double donor[128][32],
                                      const int counts[128],
                                      const uint32_t ordinary[128])
{
  if (!counts || !ordinary || group < 0 || group >= 128) {
    return -1;
  }
  int count = counts[group];
  if (count < 1 || count > 32) {
    return -1;
  }
  if (from >= 0 && from < count && (ordinary[group] & (UINT32_C(1) << from))) {
    return from;
  }
  int best = -1;
  double bestDuration = 0;
  if (source > 0 && donor) {
    for (int clip = 0; clip < count; clip++) {
      if (!(ordinary[group] & (UINT32_C(1) << clip))) {
        continue;
      }
      double duration = donor[group][clip];
      if (duration <= 0) {
        continue;
      }
      if (best < 0 || sr_segment_fit_better(duration, bestDuration, source)) {
        best = clip;
        bestDuration = duration;
      }
    }
  }
  return best >= 0 ? best : sr_segment_last_ordinary(group, counts, ordinary);
}

/*
 * 为本个 coin 选择一个可播放片段。
 *
 * 参数：
 *   coin        本次动作内的 coin 序号（从 0 递增），用于去重与缓存；
 *   source      源外观这个 coin 的片段时长，用于时长匹配（<=0 表示未知）；
 *   donor       目标外观的时长表，用于时长匹配（可为 NULL）；
 *   sourceIndex 原技能给出的片段编号，用作锚点组内的起始位置；
 *   keepGroup   外观是否“每个 coin 指定一个组”（导入的组模式）；
 *   detail/index  输入为映射后的目标组/片段，输出为最终选择。
 *
 * 选择顺序：
 *   1. 锚点组内指定的片段若还没播过，作为首选；
 *   2. 否则从该位置继续找锚点组内下一个未播放片段；
 *   3. 有源时长时，在第 1/2 步圈定的锚点组未播片段里改选时长最贴合的
 *      一个（why=fit）——只改变组内顺序，不改变“先播完本组”的规则；
 *   4. 锚点组用完后，按清单顺序借用距离最近的组，同样按源时长挑选；
 *      尾币（last）不借用，改为在本组内复读，避免最后一段看起来像
 *      换成了另一个角色；
 *   5. 整个外观都播完后才循环，循环起点避开刚播出的片段；
 *   6. keepGroup 模式下每个 coin 保留自己的组，只在该组内推进。
 *
 * 不变式：同一动作内每个 (组,片段) 只播一次；整条清单播完才循环；
 * 同一个 coin 的重复回调返回同一结果。
 *
 * 返回值：1 表示成功并写回 detail/index；0 表示无法分配。
 */
static int sr_segment_pick(SrSegmentLatch *s, int coin, double source,
                           const double donor[128][32],
                           const int counts[128],
                           const uint32_t ordinary[128], int sourceIndex,
                           uint8_t last, int keepGroup, int *detail,
                           int *index)
{
  if (coin < 0 || coin >= SR_VARIETY_COINS || !s || !detail || !index ||
      !counts || !ordinary) {
    return 0;
  }

  /* 同一个 coin 的重复回调沿用第一次的结果，保证播放一致且不重复推进。 */
  if (s->seen[coin]) {
    if (!s->groups[coin]) {
      return 0;
    }
    *detail = s->groups[coin];
    *index = s->indices[coin];
    return 1;
  }

  int requested = *detail;
  int base = s->planLength > 0 ? s->anchor : requested;
  int length = sr_segment_plan(s, base, counts, ordinary);
  if (length <= 0) {
    return 0;
  }

  int want = sourceIndex >= 0 ? sourceIndex : *index;
  int count = counts[base];
  int wantValid = base >= 0 && base < 128 && count >= 1 && count <= 32 &&
                  want >= 0 && want < count &&
                  (ordinary[base] & (UINT32_C(1) << want));
  /* 恢复按源片段序号顺序播放：首个 coin 不再因为时长匹配跳到组内最后一个片段。 */
  int useDuration = 0;

  int chosenGroup = -1;
  int chosenClip = -1;

  if (!keepGroup || requested == s->anchor) {
    /* 1/2. 先在锚点组内确定“顺序上的下一个”片段。 */
    int natural = -1;
    const char *naturalWhy = "advance";
    if (wantValid && !(s->used[base] & (UINT32_C(1) << want))) {
      natural = want;
      naturalWhy = "anchor";
    } else {
      natural = sr_segment_group_next(s, base, want, counts, ordinary);
    }

    /* 3. 组内还有候选时，用源时长改选更贴合的片段。
     *    注意只在锚点组内比较，绝不因为别的组时长更合适就提前借用。 */
    if (natural >= 0) {
      int clip = sr_segment_pick_in_group(s, base, natural, source, donor,
                                          counts, ordinary, useDuration);
      if (clip < 0) {
        clip = natural;
      }
      chosenGroup = base;
      chosenClip = clip;
      s->pos = sr_segment_plan_find(s, base, clip);
      s->why = clip == natural ? naturalWhy : "fit";
    }

    /* 4. 锚点组已用完：借用清单里第一个还有余量的组。
     *    尾币除外：最后一枚 coin 跳到别的组会像换成了另一个角色的动作。 */
    if (chosenGroup < 0 && !last) {
      int group = sr_segment_pending_group(s);
      if (group >= 0) {
        int clip = sr_segment_pick_in_group(s, group, 0, source, donor,
                                            counts, ordinary, useDuration);
        if (clip < 0) {
          clip = sr_segment_group_next(s, group, 0, counts, ordinary);
        }
        if (clip >= 0) {
          chosenGroup = group;
          chosenClip = clip;
          s->pos = sr_segment_plan_find(s, group, clip);
          s->why = "donor";
        }
      }
    }

    /* 4b. 尾币不跨组借用：留在锚点组内复读。 */
    if (chosenGroup < 0 && last) {
      int clip = sr_segment_repeat_in_group(base, want, source, donor, counts,
                                            ordinary);
      if (clip >= 0) {
        chosenGroup = base;
        chosenClip = clip;
        s->pos = sr_segment_plan_find(s, base, clip);
        s->why = "repeat";
      }
    }
  } else {
    /* keepGroup：每个 coin 指定一个组，只在该组内顺序推进。 */
    int natural = sr_segment_group_next(s, requested, wantValid ? want : 0,
                                        counts, ordinary);
    if (natural >= 0) {
      int clip = sr_segment_pick_in_group(s, requested, natural, source, donor,
                                          counts, ordinary, useDuration);
      if (clip < 0) {
        clip = natural;
      }
      chosenGroup = requested;
      chosenClip = clip;
      s->pos = -1;
      s->why = clip == natural ? "group" : "fit";
    } else {
      int group = sr_segment_pending_group(s);
      if (group >= 0) {
        int clip = sr_segment_pick_in_group(s, group, 0, source, donor,
                                            counts, ordinary, useDuration);
        if (clip < 0) {
          clip = sr_segment_group_next(s, group, 0, counts, ordinary);
        }
        if (clip >= 0) {
          chosenGroup = group;
          chosenClip = clip;
          s->pos = sr_segment_plan_find(s, group, clip);
          s->why = "donor";
        }
      }
    }
  }

  /*
   * 4. 全部片段都已播放：清空“已播放”位图，从清单头部开始下一轮。
   *    如果清单第一个片段正好是刚播出的那个，则从第二个开始，
   *    避免相邻两个 coin 播放完全相同的动画。
   */
  if (chosenGroup < 0) {
    int entry = sr_segment_plan_next(s, 0);
    if (entry < 0) {
      memset(s->used, 0, sizeof(s->used));
      int start = 0;
      if (length > 1 &&
          s->lastGroup == sr_segment_entry_group(s->plan[0]) &&
          s->lastClip == sr_segment_entry_clip(s->plan[0])) {
        start = 1;
      }
      entry = start % s->planLength;
      s->why = "cycle";
    } else {
      s->why = "donor";
    }
    chosenGroup = sr_segment_entry_group(s->plan[entry]);
    chosenClip = sr_segment_entry_clip(s->plan[entry]);
    s->pos = entry;
  }

  s->used[chosenGroup] |= UINT32_C(1) << chosenClip;
  s->lastGroup = chosenGroup;
  s->lastClip = chosenClip;
  s->seen[coin] = 1;
  s->groups[coin] = (unsigned char)chosenGroup;
  s->indices[coin] = (unsigned char)chosenClip;

  *detail = chosenGroup;
  *index = chosenClip;
  return 1;
}

#endif
