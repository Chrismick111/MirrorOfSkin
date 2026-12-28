/* No target timeline, borrowed callbacks or mutable session state. */
typedef struct {
 int part;
 const char *name;
 int64_t timeline,track,animation;
 int begin,offset,stop,lo,hi;
 int64_t sourceSprite,targetSprite;
} MosSceneSlice;
typedef struct {
 const char *source,*digest,*shared,*target,*targetDigest,*targetShared;
 int detail;
 int64_t director;
 int first,count;
} MosScenePair;
typedef struct {
 const char *source,*target,*trigger,*key;
 int detail,part,time,end,caption;
 uint32_t original[4],guid[4];
} MosSceneCue;
