#ifndef MOS_WEARER_ROUTES_H
#define MOS_WEARER_ROUTES_H
#include "wearer_stage.h"
enum MosSkillRole { MOS_ATTACK=1, MOS_COUNTER, MOS_GUARD, MOS_EVADE };
enum MosUse { MOS_ROUTE_KEEP, MOS_ROUTE_NATIVE_DEFENSE, MOS_ROUTE_BOUND, MOS_ROUTE_SLOT, MOS_ROUTE_FIT };
typedef struct {
 const char *source,*pool;
 int skill,donor;
 enum MosSkillRole role;
 int detail,target,coins;
 enum MosUse use;
 int count;
 const char *original[32];
 int targets;
 const char *worn[32];
} MosSkillRoleRow;
typedef struct {
 const char *source;
 int skill,variant,detail,coins;
 enum MosSkillRole role;
} MosSkillRequest;
typedef struct {
 MosWearer subject;
 const MosSkillRoleRow *row;
 enum MosUse use;
 int presented,form;
 MosBoundAction bound;
} MosPerformance;
typedef struct {
 int detail,part;
 const char *timeline;
} MosVisualSlot;
/* No timing, hit, damage or completion fields cross this boundary.
   sourcePart is the actual source resource slot, never the coin number. */
MosPerformance mos_performance(MosStage stage,MosSkillRequest request);
MosVisualSlot mos_pick_visual(const MosPerformance *plan,MosStage live,int sourcePart,
                              const char *sourceTimeline,int count,uint32_t attackMask);
int mos_visual_matches(const MosPerformance *plan,MosStage live,int sourcePart,
                       const char *sourceTimeline,int count,uint32_t attackMask,MosClipEvent actual);
#endif
