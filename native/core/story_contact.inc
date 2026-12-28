/* A marker supplies only a verified source clock. Never play the marker,
   borrow its source as an attack, or cross an authored link or preparation. */
MosStoryContact mos_story_contact_open(const MosContactFrame *f,int order,int coins,const int *counts,
 const uint32_t *allowed,const uint32_t *ready,const char *digest,const char *shared,const uint32_t *bound){
 MosStoryContact none={0};
 int row=contact_index(f);
 if(row<0||!counts||!allowed||order<0||order>=coins||coins>128||f->frame.source.timelineMicros!=0)return none;
 const MosBodyFrame *b=&f->frame;
 MosClipEvent c=b->source.clip;
 const MosContactRow *r=contact_rows+row;
 if(r->duration||follow_slot(r->model,c.detail,c.part))return none;
 const MosPlayerGroup *g=player_group(player_models+r->model,c.detail);
 if(!g||coins!=g->count||c.part!=order)return none;
 MosBodyPlan plan=story_select(b->visible,c.look,counts,allowed,ready,c.detail,
                    source_tier(b->from,c.detail),coins,digest,shared,bound,1);
 const MosWholeSkill *skill=&plan.chosen.skill;
 if(!skill->set.size||skill->preparation||skill->source||
    (skill->route!=MOS_GENERIC&&skill->route!=MOS_PAIRED))return none;
 int target=mos_stage_attack_part(&plan.chosen,b->visible,counts[skill->set.detail],skill->set.mask,c.part,order);
 if(target<0)return none;
 MosBodyFollow follow={plan,c.playback,b->from.presented,b->from.form,c.part,order,target};
 return (MosStoryContact){follow,row,f->durationMicros};
}
MosStoryPose mos_story_contact_at(const MosStoryContact *p,const MosContactFrame *f){
 MosStoryPose none={0};
 if(!p||!p->follow.playback||p->row<0||contact_index(f)!=p->row||f->durationMicros!=p->duration)return none;
 const MosBodyFrame *b=&f->frame;
 const MosContactRow *r=contact_rows+p->row;
 const MosBodyFollow *q=&p->follow;
 if(r->duration||q->plan.sourceIndex!=r->model||q->order!=r->part||
    q->plan.chosen.skill.source||q->plan.chosen.skill.preparation)return none;
 return story_pose_at_time(q,b->from,b->visible,b->source,b->count,b->attacks,b->bound,
                           b->source.timelineMicros,r->limit,1);
}
int mos_story_contact_confirm(const MosStoryContact *p,const MosContactFrame *f,
 const MosTrackActivity *activity,const MosNodePose *pose){
 MosStoryPose expected=mos_story_contact_at(p,f);
 if(!expected.body.model)return 0;
 int replay=expected.body.part!=p->follow.target;
 if(replay&&(!expected.director||!activity))return 0;
 const MosBodyFrame *b=&f->frame;
 MosBodyObservation out=b->rendered;
 if(!story_picture_matches(expected,out,activity,pose)||!bind_stage(b->visible,&out.clip)||
    !out.clip.timeline||strcmp(out.clip.timeline,expected.body.timelineName)||
    !mos_generic_attack(out.clip.timeline))return 0;
 return drawable_pose(activity,pose,&b->source,&p->follow.plan.chosen,b->visible,p->follow.playback,
                      out,b->count,replay?expected.director:0);
}
