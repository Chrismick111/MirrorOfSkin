#ifndef MOS_WEARER_POLICY_H
#define MOS_WEARER_POLICY_H
#include <stdint.h>
typedef struct {
 uint64_t battle, wearer, appearanceGeneration;
 uint32_t phase;
 uint64_t action;
} MosWearer;
typedef struct { int detail, size; uint32_t mask; } MosClipSet;
enum MosRoute { MOS_UNAVAILABLE, MOS_GENERIC, MOS_PAIRED, MOS_AUTHORED_ONLY };
typedef struct {
 MosWearer owner;
 MosClipSet set;
 enum MosRoute route;
 uint32_t preparation;
 /* Source is a static archive name for clip-verified skills. Each stock
    selection owns a copy of the target model, including generic choices. */
 const char *source;
 char model[128];
 int requested,expected,coins;
 /* One-based player group captured from the physical source. Zero keeps
    legacy pool-only selection. Negative means the group is unavailable.
    A calculated target slot is never permission to start playback. */
 int originGroup;
} MosWholeSkill;
typedef struct {
 unsigned owner;
 const char *key;
 unsigned audio, bubble;
 MosWearer subject;
 const char *model;
 uint64_t playback;
 const char *timeline;
 int detail,part,displayedRank;
} MosWearerLine;
typedef struct {
 MosWearer live;
 uint64_t playback; /* unique within this action, including repeated coins */
 const char *look,*timeline;
 int detail,part,displayedRank; /* zero-based visible sword rank, -1 if unknown */
} MosClipEvent;
/* Inputs are the live, phase-filtered attack masks. An empty result explicitly
   requests the original performance. No implicit idle, buff or default slot. */
MosWholeSkill mos_whole_select(MosWearer owner, const int *counts, const uint32_t *allowed,
                               int preferred, int tier, int coins);
int mos_whole_part(const MosWholeSkill *plan,MosWearer live,int order);
/* Match an authored source slot before considering the ordinary coin order.
   The caller supplies the current model and current attack mask, not a cached pose. */
int mos_stock_part(const MosWholeSkill *plan,MosWearer live,const char *target,
                   int count,uint32_t attacks,int sourcePart,int order);
MosWholeSkill mos_stock_skill(MosWearer owner,const char *source,const char *target,
 const int *counts,const uint32_t *allowed,const uint32_t *ready,int requested,int tier,int coins);
int mos_prepare_part(const MosWholeSkill *plan,MosWearer live,int authoredPart);
int mos_is_preparation(const char *timeline);
const char *mos_stock_form(const char *currentModel,const char *look);
int mos_generic_attack(const char *timeline);
/* Presentation only. IDs are serialized asset identities, never pointers.
   Caller supplies the actually displayed phase, not a pending phase change. */
typedef struct {
 const char *bundleSha256,*phaseName;
 int64_t phaseId,skeletonId;
} MosSpineAsset;
typedef struct {
 const char *animation;
 int64_t animationId;
 int layer,startMicros,durationMicros;
} MosSpineVisual;
MosSpineVisual mos_spine_visual(MosClipEvent registered,MosClipEvent actual,MosSpineAsset currentAsset);
/* Query the animation-local time for this authored part. No automatic advancement,
   borrowing a different part or substituting a default pose on a miss. */
typedef struct {
 const char *animation;
 int64_t animationId;
 int layer,positionMicros,stopMicros;
} MosSpineSample;
MosSpineSample mos_spine_attack_at(MosClipEvent registered,MosClipEvent actual,
                                 MosSpineAsset currentAsset,int timelineMicros);
/* Only call after the corresponding battle event actually occurred on this wearer.
   Multi-key, phase and conditional special events require the resolved key.
   The returned key is static.
   Availability never means that playback or bubble delivery succeeded. */
MosWearerLine mos_worn_line(MosWearer registered,MosWearer live,const char *look,
                            const char *event,const char *branch);
enum { MOS_AUDIO=1, MOS_BUBBLE=2 };
/* Separate from ordinary battle lines. A source segment belongs to its
   controller, even if its file name carries the prefix of another phase. */
typedef struct {
 MosWearer live;
 uint64_t playback;
 const char *look,*field,*timeline,*key;
 int slot;
 int32_t guid[4];
 int detail,part; /* motionList uses the observed slot, controller fields use 0,0 */
} MosControllerEvent;
typedef struct {
 MosWearer subject;
 uint64_t playback;
 const char *key;
 unsigned available;
 const void *row;
} MosControllerLine;
MosControllerLine mos_controller_line(MosWearer registered,MosControllerEvent event);
unsigned mos_controller_delivered(MosControllerEvent event,MosControllerLine line,unsigned confirmed);
/* One zero-initialized cursor per visible playback, never shared between wearers.
   Call only for observed SetFrontSkin events, never from wall clock time. */
typedef struct {
 MosWearer subject;
 uint64_t playback;
 const void *first;
 int next;
} MosFrontCursor;
const char *mos_front_change(MosFrontCursor *cursor,MosWearer registered,
 MosClipEvent event,int ordinal,int skinIndex);
MosWearerLine mos_timeline_line(MosWearer registered,MosClipEvent event,const char *branch);
unsigned mos_timeline_delivered(MosClipEvent event,MosWearerLine line,unsigned confirmed);
unsigned mos_delivered(MosWearer live,const char *look,
                       MosWearerLine line,unsigned confirmed);
#endif
