#ifdef NDEBUG
#undef NDEBUG
#endif
#include <assert.h>
#include <stdio.h>
#include "camera_policy.h"
int main(void){
 /* Explicit Spine idle uses the donor's animated body. */
 assert(sr_idle_restore_detail(18,1)==18);
 /* Missing, redirected, or non-Spine motions keep the old fallback. */
 assert(sr_idle_restore_detail(0,1)==0);
 assert(sr_idle_restore_detail(18,0)==0);
 assert(sr_idle_restore_detail(-1,0)==0);
 puts("PASS donor idle selection");
}
