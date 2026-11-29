#ifdef NDEBUG
#undef NDEBUG
#endif
#include <assert.h>
#include <stdio.h>
#include "segment_latch.h"

/* 构造一组测试数据：counts 是每组片段数，ordinary 是普通片段位图，
   donor 是目标外观的时长表（当前实现保留但未使用）。 */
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

/* 测试入口的薄封装，省掉未使用的时长参数。 */
static int pick(SrSegmentLatch *s, int coin, int sourceIndex, uint8_t last,
                double donor[128][32], int counts[128],
                uint32_t ordinary[128], int keepGroup, int *detail, int *index)
{
  return sr_segment_pick(s, coin, 0, donor, counts, ordinary, sourceIndex, last,
                         keepGroup, detail, index);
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

  puts("PASS segment allocation: anchor walk, skip linked clips, neighbour "
       "continuation, stable per-coin cache and safe cycle");
  return 0;
}
