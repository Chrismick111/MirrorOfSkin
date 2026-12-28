typedef struct {
 const char *model,*identity,*digest,*timeline,*animation,*phaseName;
 int detail,part,parts,layer,start,end;
 int64_t root,appearance,skin,component,skeleton,phase,asset,track,clip,reference;
 int labelMismatch;
} SpineSlice;
#include "spine_slices.inc"
