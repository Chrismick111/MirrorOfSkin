typedef struct {
 int start,end,first,count,roots;
 int64_t ids[3];
 uint64_t masks[4];
} SwitchPose;
typedef struct {
 const char *model,*identity,*digest,*name;
 int detail,part,parts,first,count,duration;
 int64_t root,animator,renderer,timeline,track,animation;
} SwitchAsset;
#include "switch_poses.inc"
