typedef struct {
 const char *model,*identity,*digest,*timeline;
 int64_t root,appearance,director,asset;
 int detail,part,length,first,count,voice,voices;
 int64_t pair[11];
} AccentSlot;
typedef struct {const char *key;int start,end;int32_t guid[4];} AccentVoice;
#include "accent_table.inc"
