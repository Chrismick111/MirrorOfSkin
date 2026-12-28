typedef struct {int start,end,first,count;uint64_t mask;} ActorFrame;
typedef struct {
 const char *model,*identity,*digest,*clip;
 int tier,origin,first,count,duration;
 uint32_t state;
 int64_t root,animator,renderer,controller,animation;
} ActorClip;
#include "actor_clips.inc"
