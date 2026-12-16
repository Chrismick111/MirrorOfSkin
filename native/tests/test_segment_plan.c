#ifdef NDEBUG
#undef NDEBUG
#endif
#include <assert.h>
#include <stdio.h>
#include "segment_latch.h"

/* 构造一组测试数据：counts 是每组片段数，ordinary 是普通片段位图，
   donor 是目标外观的时长表（用于时长匹配测试）。 */
static void setup(int counts[128], uint32_t ordinary[128],
                  double donor[128][32])
{
  memset(counts, 0, sizeof(int) * 128);
  memset(ordinary, 0, sizeof(uint32_t) * 128);
  for (int detail = 0; detail < 128; detail++) {
    for (int clip = 0; clip < 32; clip++) {
      donor[detail][clip] = 0;
    }
  }
}

/* 测试入口的薄封装：不带源时长，验证“无时长数据时退化为旧顺序逻辑”。 */
static int pick(SrSegmentLatch *s, int coin, int sourceIndex, uint8_t last,
                double donor[128][32], int counts[128],
                uint32_t ordinary[128], int keepGroup, int *detail, int *index)
{
  return sr_segment_pick(s, coin, 0, donor, counts, ordinary, sourceIndex, last,
                         keepGroup, detail, index);
}

/* 带源片段时长的封装，验证“等长片段优先”。 */
static int pick_fit(SrSegmentLatch *s, int coin, double source, int sourceIndex,
                    uint8_t last, double donor[128][32], int counts[128],
                    uint32_t ordinary[128], int *detail, int *index)
{
  return sr_segment_pick(s, coin, source, donor, counts, ordinary, sourceIndex,
                         last, 0, detail, index);
}

int main(void)
{
  /* 1. 同一次动作中 viewer 被替换时不能重建清单，否则后续 coin 会重新
        从第一个片段开始；动作/外观/舞台/形态变化时才重建。 */
  SrSegmentLatch scope = {0};
  assert(sr_segment_scope(&scope, (void *)1, (void *)2, (void *)3, 0, 0) == 1);
  assert(sr_segment_scope(&scope, (void *)1, (void *)4, (void *)3, 0, 0) == 0);
  assert(sr_segment_scope(&scope, (void *)1, (void *)4, (void *)3, 0, 1) == 1);

  int counts[128];
  uint32_t ordinary[128];
  double donor[128][32];
  SrSegmentLatch latch = {0};

  /* 2. 第一个 coin 指定锚点组，后续 coin 依次推进到未播放的片段。 */
  setup(counts, ordinary, donor);
  counts[7] = 3;
  ordinary[7] = 0x7; /* 片段 0、1、2 都是普通片段 */
  int detail = 7;
  int index = 0;
  assert(pick(&latch, 0, 1, 0, donor, counts, ordinary, 0, &detail, &index));
  assert(detail == 7 && index == 1);
  assert(pick(&latch, 1, 1, 0, donor, counts, ordinary, 0, &detail, &index));
  assert(detail == 7 && index == 2);
  assert(pick(&latch, 2, 1, 0, donor, counts, ordinary, 0, &detail, &index));
  assert(detail == 7 && index == 0);

  /* 3. 连线片段（位图未置位）必须跳过；源片段越界时从组内第一个未播放
        的片段开始。 */
  setup(counts, ordinary, donor);
  sr_segment_clear(&latch);
  counts[7] = 3;
  ordinary[7] = 0x5; /* 片段 1 是连线片段，不参与补位 */
  assert(pick(&latch, 0, 1, 0, donor, counts, ordinary, 0, &detail, &index));
  assert(detail == 7 && index == 2);

  sr_segment_clear(&latch);
  detail = 7;
  index = 0;
  assert(pick(&latch, 0, 9, 0, donor, counts, ordinary, 0, &detail, &index));
  assert(detail == 7 && index == 0);

  /* 4. 锚点组片段不够时，继续借用邻近组的未播放片段，而不是重复本组
        最后一个片段（旧的尾币复读问题）。 */
  setup(counts, ordinary, donor);
  sr_segment_clear(&latch);
  counts[7] = 2;
  ordinary[7] = 0x3;
  counts[8] = 3;
  ordinary[8] = 0x7;
  counts[9] = 1;
  ordinary[9] = 0x1;
  int expectGroup[4] = {7, 7, 8, 8};
  int expectIndex[4] = {0, 1, 0, 1};
  for (int coin = 0; coin < 4; coin++) {
    assert(pick(&latch, coin, coin, 0, donor, counts, ordinary, 0, &detail,
                &index));
    assert(detail == expectGroup[coin] && index == expectIndex[coin]);
  }

  /* 5. 最后一个 coin 不再强制跳到组内末位片段，仍按顺序推进。 */
  setup(counts, ordinary, donor);
  sr_segment_clear(&latch);
  counts[9] = 3;
  ordinary[9] = 0x7;
  assert(pick(&latch, 0, 0, 1, donor, counts, ordinary, 0, &detail, &index));
  assert(detail == 9 && index == 0);

  /* 6. 锚点组不存在时，从距离最近的可用组开始。锚点 12 到组 9 的距离
        是 3，到组 8 是 4，因此优先组 9。 */
  setup(counts, ordinary, donor);
  sr_segment_clear(&latch);
  counts[8] = 2;
  ordinary[8] = 0x3;
  counts[9] = 2;
  ordinary[9] = 0x3;
  detail = 12;
  index = 0;
  assert(pick(&latch, 0, 0, 0, donor, counts, ordinary, 0, &detail, &index));
  assert(detail == 9 && index == 0);
  assert(pick(&latch, 1, 1, 0, donor, counts, ordinary, 0, &detail, &index));
  assert(detail == 9 && index == 1);

  /* 7. keepGroup 模式：每个 coin 自带目标组，只在组内顺序推进。 */
  setup(counts, ordinary, donor);
  sr_segment_clear(&latch);
  counts[7] = 2;
  ordinary[7] = 0x3;
  counts[8] = 2;
  ordinary[8] = 0x3;
  detail = 7;
  index = 0;
  assert(pick(&latch, 0, 0, 0, donor, counts, ordinary, 1, &detail, &index));
  assert(detail == 7 && index == 0);
  detail = 8;
  index = 0;
  assert(pick(&latch, 1, 0, 0, donor, counts, ordinary, 1, &detail, &index));
  assert(detail == 8 && index == 0);
  assert(pick(&latch, 2, 0, 0, donor, counts, ordinary, 1, &detail, &index));
  assert(detail == 8 && index == 1);

  /* 8. 相同的输入在新动作中必须得到相同结果，不能受上一次动作影响。 */
  setup(counts, ordinary, donor);
  counts[7] = 2;
  ordinary[7] = 0x3;
  counts[8] = 2;
  ordinary[8] = 0x3;
  SrSegmentLatch freshA = {0};
  SrSegmentLatch freshB = {0};
  int detailA = 7;
  int indexA = 0;
  int detailB = 7;
  int indexB = 0;
  assert(pick(&freshA, 0, 1, 0, donor, counts, ordinary, 0, &detailA, &indexA));
  assert(pick(&freshB, 0, 1, 0, donor, counts, ordinary, 0, &detailB, &indexB));
  assert(detailA == detailB && indexA == indexB);

  /* 9. 同一个 coin 的重复回调必须返回同一片段，且不会推进播放清单。 */
  int detailAgain = 7;
  int indexAgain = 0;
  assert(pick(&freshA, 0, 1, 0, donor, counts, ordinary, 0, &detailAgain,
              &indexAgain));
  assert(detailAgain == detailA && indexAgain == indexA);

  /* 10. 只有整个外观都播放过之后才允许循环，且循环起点避开刚播出的
         片段，避免相邻两币完全相同。 */
  setup(counts, ordinary, donor);
  sr_segment_clear(&latch);
  counts[7] = 1;
  ordinary[7] = 0x1;
  counts[8] = 1;
  ordinary[8] = 0x1;
  detail = 7;
  index = 0;
  assert(pick(&latch, 0, 0, 0, donor, counts, ordinary, 0, &detail, &index));
  assert(detail == 7 && index == 0);
  assert(pick(&latch, 1, 1, 0, donor, counts, ordinary, 0, &detail, &index));
  assert(detail == 8 && index == 0);
  assert(pick(&latch, 2, 2, 0, donor, counts, ordinary, 0, &detail, &index));
  assert(detail == 7 && index == 0);

  /* 10b. 播放清单耗尽后应从头部继续整条清单，而不是在两个片段之间
          来回跳动。清单顺序为 7:0、7:1、8:0、8:1。 */
  setup(counts, ordinary, donor);
  sr_segment_clear(&latch);
  counts[7] = 2;
  ordinary[7] = 0x3;
  counts[8] = 2;
  ordinary[8] = 0x3;
  detail = 7;
  index = 0;
  int cycleGroup[6] = {7, 7, 8, 8, 7, 7};
  int cycleIndex[6] = {0, 1, 0, 1, 0, 1};
  for (int coin = 0; coin < 6; coin++) {
    assert(pick(&latch, coin, coin % 2, 0, donor, counts, ordinary, 0,
                &detail, &index));
    assert(detail == cycleGroup[coin] && index == cycleIndex[coin]);
  }

  /* 11. 组 17 不是授权攻击组，不能作为补位候选。 */
  setup(counts, ordinary, donor);
  sr_segment_clear(&latch);
  counts[17] = 2;
  ordinary[17] = 0x3;
  detail = 7;
  index = 0;
  assert(!pick(&latch, 0, 0, 0, donor, counts, ordinary, 0, &detail, &index));

  /* 12. 恢复按源片段序号顺序播放：首个 coin 不再因为时长匹配跳到组内最后一个片段。 */
  setup(counts, ordinary, donor);
  sr_segment_clear(&latch);
  counts[9] = 6;
  ordinary[9] = 0x3f;
  donor[9][0] = 0.550;
  donor[9][1] = 0.750;
  donor[9][2] = 1.583;
  donor[9][3] = 1.683;
  donor[9][4] = 2.050;
  donor[9][5] = 0.600;
  detail = 9;
  index = 0;
  assert(pick_fit(&latch, 0, 1.600, 0, 0, donor, counts, ordinary, &detail,
                  &index));
  assert(detail == 9 && index == 0);
  assert(!strcmp(latch.why, "anchor"));

  /* 13. 即使时长表存在，也不改变组内序号顺序。 */
  setup(counts, ordinary, donor);
  sr_segment_clear(&latch);
  counts[9] = 2;
  ordinary[9] = 0x3;
  donor[9][0] = 0.950;
  donor[9][1] = 1.050;
  detail = 9;
  index = 0;
  assert(pick_fit(&latch, 0, 1.000, 0, 0, donor, counts, ordinary, &detail,
                  &index));
  assert(detail == 9 && index == 0);

  /* 14. 锚点组还有未播片段时，不能提前借用其他组。 */
  setup(counts, ordinary, donor);
  sr_segment_clear(&latch);
  counts[9] = 2;
  ordinary[9] = 0x3;
  counts[8] = 1;
  ordinary[8] = 0x1;
  donor[9][0] = 0.550;
  donor[9][1] = 2.050;
  donor[8][0] = 1.000;
  detail = 9;
  index = 0;
  assert(pick_fit(&latch, 0, 1.000, 0, 0, donor, counts, ordinary, &detail,
                  &index));
  assert(detail == 9 && index == 0);
  assert(!strcmp(latch.why, "anchor"));
  assert(pick_fit(&latch, 1, 1.000, 1, 0, donor, counts, ordinary, &detail,
                  &index));
  assert(detail == 9 && index == 1);
  /* 锚点组播完后才借用组 8。 */
  assert(pick_fit(&latch, 2, 1.000, 2, 0, donor, counts, ordinary, &detail,
                  &index));
  assert(detail == 8 && index == 0);
  assert(!strcmp(latch.why, "donor"));

  /* 15. 尾币请求越界序号（源组只有 3 个普通片段却请求 index=3）时，
         规划器仍应继续推进锚点组，而不是直接失败或原地复读。 */
  setup(counts, ordinary, donor);
  sr_segment_clear(&latch);
  counts[9] = 3;
  ordinary[9] = 0x7;
  detail = 9;
  index = 3; /* 越界：组内只有 0/1/2 */
  assert(pick(&latch, 0, 3, 1, donor, counts, ordinary, 0, &detail, &index));
  assert(detail == 9 && (index == 0 || index == 1 || index == 2));
  int firstDetail = detail;
  int firstIndex = index;
  /* 同一 coin 的重复回调保持一致。 */
  int againDetail = 9;
  int againIndex = 3;
  assert(pick(&latch, 0, 3, 1, donor, counts, ordinary, 0, &againDetail,
              &againIndex));
  assert(againDetail == firstDetail && againIndex == firstIndex);
  /* 后续 coin 继续使用组内其它未播放片段，不能重复。 */
  assert(pick(&latch, 1, 3, 0, donor, counts, ordinary, 0, &detail, &index));
  assert(detail == 9 && index != firstIndex);

  /* 15b. 尾币不跨组借用：锚点组播完后，最后一枚 coin 在本组内复读，
   *      不能跳到邻近组（否则看起来像换成了别的角色）。
   *      组 8 只有 0/1/2 三段，第 4 枚 coin 请求 8:3 时越界。 */
  setup(counts, ordinary, donor);
  sr_segment_clear(&latch);
  counts[8] = 3;
  ordinary[8] = 0x7;
  counts[7] = 2;
  ordinary[7] = 0x3;
  donor[8][0] = 2.500;
  donor[8][1] = 1.300;
  donor[8][2] = 0.800;
  detail = 8;
  index = 0;
  for (int coin = 0; coin < 3; coin++) {
    assert(pick_fit(&latch, coin, 0.900, coin, 0, donor, counts, ordinary,
                    &detail, &index));
    assert(detail == 8);
  }
  /* 源时长 1.300：组 8 内最接近的是 1.300，而不是邻近组的 7:x。 */
  assert(pick_fit(&latch, 3, 1.300, 3, 1, donor, counts, ordinary, &detail,
                  &index));
  assert(detail == 8 && index == 1);
  assert(!strcmp(latch.why, "repeat"));
  /* 非尾币仍按清单借用邻近组，尾币规则不能扩散到普通 coin。 */
  setup(counts, ordinary, donor);
  sr_segment_clear(&latch);
  counts[8] = 1;
  ordinary[8] = 0x1;
  counts[7] = 1;
  ordinary[7] = 0x1;
  detail = 8;
  index = 0;
  assert(pick(&latch, 0, 0, 0, donor, counts, ordinary, 0, &detail, &index));
  assert(detail == 8 && index == 0);
  assert(pick(&latch, 1, 1, 0, donor, counts, ordinary, 0, &detail, &index));
  assert(detail == 7 && index == 0 && !strcmp(latch.why, "donor"));

  /* 16. 规范源组仍随技能首币缓存，但片段选择按序号顺序推进。 */
  setup(counts, ordinary, donor);
  sr_segment_clear(&latch);
  counts[8] = 3;
  ordinary[8] = 0x7;
  donor[8][0] = 2.267;
  donor[8][1] = 1.267;
  donor[8][2] = 1.367;
  double source[128][32];
  memset(source, 0, sizeof(source));
  source[12][1] = 1.200;
  source[10][1] = 1.467;
  latch.sourceDetail = 12;
  detail = 8;
  index = 0;
  double first = sr_segment_source_seconds(source, latch.sourceDetail, 1);
  double variant = sr_segment_source_seconds(source, 10, 1);
  assert(first == 1.200 && variant == 1.467);
  assert(sr_segment_source_seconds(source, 12, 32) == 0);
  assert(sr_segment_source_seconds(source, -1, 1) == 0);
  assert(sr_segment_source_seconds(NULL, 12, 1) == 0);
  assert(pick_fit(&latch, 0, first, 0, 0, donor, counts, ordinary, &detail,
                  &index));
  assert(detail == 8 && index == 0);
  assert(!strcmp(latch.why, "anchor"));
  /* 下一币按组内序号继续推进。 */
  assert(pick_fit(&latch, 1, first, 1, 0, donor, counts, ordinary, &detail,
                  &index));
  assert(detail == 8 && index == 1);

  /* 17. 非攻击演出过滤：Reload/Buff/Special 是独立 token 时排除；
   *     角色名里的 Buffe/Buffet 必须保留，Duel_Win 不在过滤范围内。 */
  assert(sr_attack_timeline("Yisang_DeadButterfly_S1_Timeline_1"));
  assert(!sr_attack_timeline("Yisang_DeadButterfly_Reload_Timeline_2"));
  assert(!sr_attack_timeline("Yisang_DeadButterfly_reload_Timeline_1"));
  assert(!sr_attack_timeline("Sinclair_Buffet_Special_Timeline_1"));
  assert(!sr_attack_timeline("LittleBuffe_Buff_Timeline_1"));
  assert(sr_attack_timeline("LittleBuffe_S1_Timeline_1"));
  assert(sr_attack_timeline("Sinclair_Buffet_S2_Timeline"));
  assert(sr_attack_timeline("Index_father_Duel_Win_Timeline_1"));
  assert(!sr_attack_timeline(NULL));

  /* 18. 跨施放锚点缓存：按外观 + 档位复用第一次的锚点与规范源组；
   *     换外观时整组作废，非法档位不能写入。 */
  {
    char look[96];
    int groups[SR_ANCHOR_TIERS];
    int sources[SR_ANCHOR_TIERS];
    int source = -1;
    sr_anchor_reset(look, groups, sources);
    assert(sr_anchor_get(look, groups, sources, "10117", 2, &source) == -1);
    sr_anchor_set(look, groups, sources, "10117", 2, 11, 15);
    assert(sr_anchor_get(look, groups, sources, "10117", 2, &source) == 11);
    assert(source == 15);
    assert(sr_anchor_get(look, groups, sources, "10117", 3, &source) == -1);
    assert(sr_anchor_get(look, groups, sources, "10104", 2, &source) == -1);
    sr_anchor_set(look, groups, sources, "10104", 2, 8, 9);
    assert(sr_anchor_get(look, groups, sources, "10117", 2, &source) == -1);
    assert(sr_anchor_get(look, groups, sources, "10104", 2, &source) == 8);
    assert(source == 9);
    sr_anchor_set(look, groups, sources, "10104", 0, 7, 7);
    assert(sr_anchor_get(look, groups, sources, "10104", 0, &source) == -1);
  }

  puts("PASS segment allocation: anchor walk, skip linked clips, neighbour "
       "continuation, stable per-coin cache, canonical source timing, "
       "attack timeline filter, cross-cast anchor cache and safe cycle");
  return 0;
}
