#ifndef SR_ACTION_CORRESPONDENCE_H
#define SR_ACTION_CORRESPONDENCE_H

typedef struct {const char *source,*appearance,*id,*type;} SrActionCorrespondence;
#include "action_correspondence_data.inc"

static const SrActionCorrespondence *sr_action_correspondence(const char *source,const char *appearance){
 if(!source||!appearance||!sr_player_number(source))return NULL;
 size_t left=0,right=sizeof(sr_action_correspondences)/sizeof(*sr_action_correspondences);
 while(left<right){
  size_t mid=left+(right-left)/2;
  const SrActionCorrespondence *row=&sr_action_correspondences[mid];
  int order=strncmp(source,row->source,5);
  if(!order)order=strcmp(appearance,row->appearance);
  if(!order)return row;
  if(order<0)right=mid;
  else left=mid+1;
 }
 return NULL;
}

#endif
