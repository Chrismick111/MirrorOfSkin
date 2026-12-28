#ifndef MOS_WEARER_STAGE_H
#define MOS_WEARER_STAGE_H
#include "wearer_policy.h"
#include "stage_groups.h"
/* The group comes from the workbench's already parsed, draw-selected table.
   pending is a request. Only presented can supply current clips or lines. */
typedef struct {
 MosWearer live;
 int presented,pending,form;
 char identity[64];
} MosStage;
typedef struct {
 int detail,part;
 const char *asset;
 unsigned first,clips,effectFirst,effects;
} MosTransition;
typedef struct {
 const char *source,*pool;
 int skill,variant,detail,donor,target,coins,count;
 const char *original[32],*worn[32];
} MosBoundSkill;
typedef struct {
 const MosBoundSkill *binding; /* static catalog */
 MosWearer registered;
 int presented,form;
} MosBoundAction;
MosBoundAction mos_skill_binding(MosStage stage,const char *source,
 int skill,int variant,int detail,int coins);
int mos_bound_part(MosBoundAction action,MosStage stage,
 int sourcePart,const char *sourceTimeline,int targetCount,uint32_t attacks,
 const char *targetTimeline);
/* Validate the actual asset immediately before starting an ordinary attack.
   Pass exactly one plan. Return 0 to retain the original animation and voice. */
int mos_attack_matches(const MosWholeSkill *ordinary,const MosBoundAction *bound,
 const MosStage *stage,MosClipEvent actual,int sourcePart,const char *sourceTimeline,
 int order,int count,uint32_t attacks);
MosStage mos_presented_stage(MosWearer live,const SrSgGroup *group,
 const SrSgStatus *status,const char *actual,int form,int previous);
/* Select once from the currently visible form. Counts stay physical. A
   pending stage must not advance the selection or take over an old coin.
   Pass 128 physical slots for counts, allowed and any preparation mask.
   A player stage uses the pool ID and visible form. Supply the actual prefab
   name in MosClipEvent.look for the final comparison. A standalone stock
   alternate uses its own story pool identity and local form zero. Never
   reuse the numeric entry's form index or playback receipts for it. */
typedef struct { MosWholeSkill skill; int presented,form; } MosStageAttack;
MosStageAttack mos_stage_attack(MosStage s,const char *source,const int *counts,const uint32_t *allowed,
 const uint32_t *ready,int requested,int tier,int coins);
int mos_stage_attack_part(const MosStageAttack *p,MosStage s,int count,uint32_t attacks,int sourcePart,int order);
int mos_stage_attack_matches(const MosStageAttack *p,MosStage s,MosClipEvent e,int sourcePart,
 const char *original,int order,int count,uint32_t attacks);
/* A matching timeline alone cannot authorize hiding the original body.
   Values are local asset IDs for the observed bundle and presented actor.
   Capture playback at segment entry, never reuse it for the next coin. */
typedef struct {int64_t renderer,sprite;} MosBodyLayer;
typedef struct {
 MosClipEvent clip;
 const char *digest;
 int64_t animator,renderer,timeline,binding,track,animation,sprite;
 int timelineMicros,clipMicros,clipStartMicros;
 /* Actual output binding resolved on this playback. Never infer from a name. */
 int64_t boundAnimator;
 /* For composite models supply the observed body sprite and all renderer
    entries sorted by signed ID, including empty layers. For a parts-only
    story model an observed empty primary must also appear as {renderer,0}
    in the complete layer list. Missing observations always fail. Borrowed for this call. */
 const MosBodyLayer *layers;
 int layerCount;
 const char *sharedDigest; /* sprite bundle SHA-256 if separate */
} MosBodyObservation;
int mos_stage_attack_drawable(const MosStageAttack *plan,MosStage stage,uint64_t playback,
 MosBodyObservation observed,int sourcePart,const char *original,int order,int count,uint32_t attacks);
/* Same draw sample as the observed body. The director must be playing,
   with exactly one output to the active and enabled animator of this wearer.
   Never substitute the serialized enabled flag for the current state. */
typedef struct {
 MosWearer owner;
 uint64_t playback;
 int64_t director,animator,timeline,track,animation;
 int timelineMicros,playing,activeAndEnabled,outputs;
} MosTrackActivity;
int mos_stage_track_drawable(const MosStageAttack *plan,MosStage stage,uint64_t playback,
 MosBodyObservation observed,int sourcePart,const char *original,int order,int count,uint32_t attacks,
 MosTrackActivity activity);
/* Motion hierarchy observation from this same actor and draw sample.
   Count ALL active pose roots under the body, including idle and non-skill
   siblings. Supply the unique active-in-hierarchy pose ID and every assigned
   child renderer (even hidden variants) plus the empty primary in layers.
   Bit j is set only for layer j confirmed visible on this actor. */
typedef struct {int64_t activeFrame;int activeCount;uint64_t visible;} MosNodePose;
/* For node tracks serialized without an actor, require both the active pose
   and the director's currently bound output in the same sample. */
int mos_stage_active_node_drawable(const MosStageAttack *plan,MosStage stage,uint64_t playback,
 MosBodyObservation observed,int sourcePart,const char *original,int order,int count,uint32_t attacks,
 MosTrackActivity activity,MosNodePose pose);
int mos_stage_node_drawable(const MosStageAttack *plan,MosStage stage,uint64_t playback,
 MosBodyObservation observed,int sourcePart,const char *original,int order,int count,uint32_t attacks,
 MosNodePose pose);
/* Preflight before borrowing a player or story body. The live binding array has 128
   entries, marking only parts with confirmed direct actor bindings. NULL means
   none. Whole authored pairs remain intact. No choice means keep the original. */
typedef struct {
 MosStageAttack chosen;
 uint32_t liveMask,requiredBindings;
 int sourceIndex,sourceDetail;
} MosBodyPlan;
MosBodyPlan mos_body_select(MosStage s,const char *source,const int *counts,const uint32_t *allowed,
 const uint32_t *ready,int requested,int tier,int coins,const char *digest,const char *sharedDigest,
 const uint32_t *liveBindings);
int mos_body_part(const MosBodyPlan *p,MosStage s,int count,uint32_t attacks,uint32_t bound,
 int sourcePart,int order);
int mos_body_source_matches(const MosBodyPlan *p,const char *sourceModel,int sourcePart,const char *original);
int mos_body_drawable(const MosBodyPlan *p,MosStage s,uint64_t playback,MosBodyObservation observed,
 int sourcePart,const char *sourceModel,const char *original,int order,int count,uint32_t attacks,uint32_t bound);
/* Body-only presentation for an observed original skill. The original owns
   the director, camera, timing, hit events, voice and bubbles. Never play the
   borrowed timeline. Request a pose, then confirm the actual rendered frame. */
typedef struct {
 MosBodyPlan plan;
 uint64_t playback;
 int fromStage,fromForm,part,order,target;
} MosBodyFollow;
typedef struct {
 const char *model,*digest,*sharedDigest,*timelineName;
 int detail,part,timelineMicros,clipStartMicros,clipMicros;
 int64_t animator,renderer,timeline,binding,track,animation,sprite;
 const MosBodyLayer *layers;
 int layerCount;
 int64_t alternateTrack; /* Equivalent direct track only if an actual binding confirms it. */
} MosBodyPose;
MosBodyFollow mos_body_follow_open(MosStage from,MosStage visible,MosBodyObservation source,
 int order,int coins,const int *counts,const uint32_t *allowed,const uint32_t *ready,
 const char *digest,const char *sharedDigest,const uint32_t *bindings);
MosBodyPose mos_body_follow_at(const MosBodyFollow *p,MosStage from,MosStage visible,
 MosBodyObservation source,int count,uint32_t attacks,uint32_t bound);
int mos_body_follow_confirm(const MosBodyFollow *p,MosStage from,MosStage visible,
 MosBodyObservation source,int count,uint32_t attacks,uint32_t bound,MosBodyObservation rendered);
/* A story pose may have an empty primary sprite and visible body layers.
   body.model==NULL keeps the original. A proposal never proves a draw.
   For a story donor open with mos_body_follow_open. Pass the selected
   physical count, original mask and current live bindings to each sample.
   The extended API also handles nodes and director-dependent tracks.
   For observed paired attacks only, follow.target keeps the logical part.
   If body.part differs, it names a verified display slice of the same
   animation in this skill. Require that physical track's live evidence.
   Do not start its timeline or redirect any events, dialogue or gameplay.
   The preflight selector remains strict and cannot authorize a replay.
   Do not derive observed activity or visibility from this proposal. */
typedef struct {
 MosBodyPose body;
 int64_t director,activeFrame;
 int displayedRank;
} MosStoryPose;
MosStoryPose mos_story_follow_at(const MosBodyFollow *p,MosStage from,MosStage visible,
 MosBodyObservation source,int count,uint32_t attacks,uint32_t bound);
int mos_story_follow_confirm(const MosBodyFollow *p,MosStage from,MosStage visible,MosBodyObservation source,
 int count,uint32_t attacks,uint32_t bound,MosBodyObservation rendered,
 const MosTrackActivity *activity,const MosNodePose *pose);
MosTransition mos_stock_transition(MosWearer registered,MosStage stage,const char *source,
 int skill,int detail,int part,const char *availableAsset);
MosWearerLine mos_stage_line(MosWearer registered,MosStage stage,MosClipEvent event,const char *branch);
unsigned mos_stage_delivered(MosStage stage,MosClipEvent event,MosWearerLine line,unsigned confirmed);
/* One receipt per actual voice event. Unlike a skill marker, a reaction can
   occur outside an action. The caller supplies the displayed actor and the
   already resolved complete event key, never a candidate selected by order. */
typedef struct {
 MosWearer speaker;
 uint64_t occurrence;
 const char *model,*event,*key;
 int form;
} MosSpeechEvent;
typedef struct {
 MosWearerLine line;
 const char *event;
 int presented,form;
 unsigned delivered;
} MosSpeech;
MosSpeech mos_speech_open(MosStage visible,MosSpeechEvent event);
unsigned mos_speech_confirm(MosSpeech *speech,MosStage visible,MosSpeechEvent event,unsigned channels);
/* For an observed presentation callback whose declared UnitScript differs from
   the visual catalog owner. unit is the source appearance's static unit ID,
   not the wearer's ID. Never infer it from a phase, a team or a parent. Use
   one receipt path per occurrence. This leaves MosSpeech and its ABI intact. */
typedef struct {unsigned unit,script;} MosScriptSource;
typedef struct {MosSpeech speech;MosScriptSource source;} MosScriptSpeech;
MosScriptSpeech mos_script_speech_open(MosStage visible,MosSpeechEvent event,MosScriptSource source);
unsigned mos_script_speech_confirm(MosScriptSpeech *receipt,MosStage visible,MosSpeechEvent event,
                                   MosScriptSource source,unsigned channels);
/* Owner thread, one cursor per actual clip playback, shared by all its markers.
   Use this OR the legacy line resolver for a segment, never both. Open from
   the presented model and observed bundle, not a queued costume or numeric id. */
typedef struct {
 MosWearer subject;
 uint64_t playback,audioDone,bubbleDone;
 int presented,form;
 const void *first;
} MosFormPlayback;
typedef struct {
 MosClipEvent clip;
 const char *digest,*key;
 int startMicros; /* serialized marker time, not a runtime clock */
 uint32_t guid[4];
} MosFormEvent;
MosFormPlayback mos_form_open(MosStage stage,MosClipEvent clip,const char *digest);
MosControllerLine mos_form_marker(const MosFormPlayback *p,MosStage stage,MosFormEvent event);
/* Return only newly confirmed channels. A lookup alone does not suppress anything. */
unsigned mos_form_delivered(MosFormPlayback *p,MosStage stage,MosFormEvent event,
                           MosControllerLine line,unsigned confirmed);
/* Optional dialogue for borrowed bodies only. Keep one owner-thread cursor
   per segment, never also dispatch native marker events for that segment.
   Open at the start of the follow plan. Only the confirmed current picture
   can offer lines. Consume each set bit once in this tick. Suppress the
   wearer's original channel only for a successful delivery acknowledgement. */
typedef struct {
 MosStage from,visible;
 MosBodyObservation source,rendered;
 int count;
 uint32_t attacks,bound;
} MosBodyFrame;
typedef struct {
 MosBodyFollow follow;
 MosFormPlayback lines;
 int sourceTime,targetTime;
 uint64_t due;
} MosBodyDialogue;
MosBodyDialogue mos_body_dialogue_open(MosBodyFollow follow);
uint64_t mos_body_dialogue_update(MosBodyDialogue *p,const MosBodyFrame *frame);
MosControllerLine mos_body_dialogue_line(const MosBodyDialogue *p,const MosBodyFrame *frame,int slot);
unsigned mos_body_dialogue_delivered(MosBodyDialogue *p,const MosBodyFrame *frame,int slot,
                                     MosControllerLine line,unsigned confirmed);
/* Optional fixed cadence for one playback. First tick is phaseMicros after
   the segment begins. Discard on speed/cadence or playback change. The
   original timeline is never advanced. Use actual frames for every ACK. */
typedef struct {
 MosBodyDialogue dialogue;
 int first,last,begin,end,sourceDuration,targetDuration;
 int adjusted,insufficient;
} MosBodyPresentation;
MosBodyPresentation mos_body_schedule(MosBodyFollow follow,int hz,int phaseMicros);
MosBodyPose mos_body_present_at(const MosBodyPresentation *p,const MosBodyFrame *f);
int mos_body_present_confirm(const MosBodyPresentation *p,const MosBodyFrame *f);
uint64_t mos_body_present_update(MosBodyPresentation *p,const MosBodyFrame *f);
MosControllerLine mos_body_present_line(const MosBodyPresentation *p,const MosBodyFrame *f,int slot);
unsigned mos_body_present_delivered(MosBodyPresentation *p,const MosBodyFrame *f,int slot,
                                    MosControllerLine line,unsigned confirmed);
/* Variable cadence. Use one stream per playback INSTEAD of a fixed clock.
   maxGapMicros is the maximum expected timeline step, not the display Hz.
   The cursor advances only on an actual matching rendered frame. Gaps
   without a visible source stay empty. Discard on seek or stage change. */
typedef struct {
 MosBodyDialogue dialogue;
 int maxGapMicros,lastWindow;
 int64_t firstSprite;
 int moved;
} MosBodyStream;
MosBodyStream mos_body_stream_open(MosBodyFollow follow,int maxGapMicros);
MosBodyPose mos_body_stream_at(const MosBodyStream *stream,const MosBodyFrame *frame);
int mos_body_stream_confirm(const MosBodyStream *stream,const MosBodyFrame *frame);
uint64_t mos_body_stream_update(MosBodyStream *stream,const MosBodyFrame *frame);
MosControllerLine mos_body_stream_line(const MosBodyStream *stream,const MosBodyFrame *frame,int slot);
unsigned mos_body_stream_delivered(MosBodyStream *stream,const MosBodyFrame *frame,int slot,
                                  MosControllerLine line,unsigned confirmed);
/* Optional visual prelude on the first ordinary strike only. At open the
   rendered field must describe the actual Ready binding at time zero. This
   is not a rendered acknowledgement. No original director is started or
   retimed. For a declined open, use the existing stream. Do not run both. */
typedef struct {
 MosBodyStream strike;
 MosBodyDialogue lead;
 int row,duration,opened;
} MosWindup;
/* Unified stream. The original follow plan must already match the source
   and current attack mask. Missing Ready bindings and short sources keep
   the regular strike path. An empty strike.maxGapMicros declines both.
   Use the same at/confirm/update/line/delivered calls for both routes. */
MosWindup mos_skill_stream_open(MosBodyFollow follow,const MosBodyFrame *initial,int maxGapMicros);
/* Select the stream from the actual source clock and live target masks.
   For a verified non-looping final hold, supply the observed local clip
   time and actual sprite on every frame. Never infer a sprite from time.
   Use the selected detail for frame.count/attacks/bound on every call. */
MosWindup mos_skill_stream_begin(const MosBodyFrame *f,int order,int coins,
 const int *counts,const uint32_t *allowed,const uint32_t *ready,const char *digest,
 const char *sharedDigest,const uint32_t *bindings,int maxGapMicros);
/* Strict version for callers that explicitly require a Ready. */
MosWindup mos_windup_open(MosBodyFollow follow,const MosBodyFrame *initial,int maxGapMicros);
MosBodyPose mos_windup_at(const MosWindup *p,const MosBodyFrame *f);
int mos_windup_confirm(const MosWindup *p,const MosBodyFrame *f);
uint64_t mos_windup_update(MosWindup *p,const MosBodyFrame *f);
MosControllerLine mos_windup_line(const MosWindup *p,const MosBodyFrame *f,int slot);
unsigned mos_windup_delivered(MosWindup *p,const MosBodyFrame *f,int slot,MosControllerLine line,unsigned channels);

/* Source-only fallback for an already playing, visible stock action whose
   body track is a hold, prop, grab or a confirmed short stock cut. Require the exact authored timing
   marker and observed presentation window. Open once at segment entry
   (time zero). Supply the actual duration, not the effect duration.
   Select only one path per segment. Discard on hide or discontinuity.
   Never fire the marker. The original owns camera, grab and combat. */
typedef struct {
 MosBodyFrame frame;
 int64_t track,marker;
 int markerMicros,durationMicros,visibleBody;
} MosContactFrame;
typedef struct {
 MosBodyDialogue dialogue;
 int row,duration;
 int cutMicros,keyMicros,bodyDuration;
} MosContactPlay;
MosContactPlay mos_contact_open(const MosContactFrame *f,int order,int coins,const int *counts,
 const uint32_t *allowed,const uint32_t *ready,const char *digest,const char *shared,const uint32_t *bound);
MosBodyPose mos_contact_at(const MosContactPlay *p,const MosContactFrame *f);
int mos_contact_confirm(const MosContactPlay *p,const MosContactFrame *f);
uint64_t mos_contact_update(MosContactPlay *p,const MosContactFrame *f);
MosControllerLine mos_contact_line(const MosContactPlay *p,const MosContactFrame *f,int slot);
unsigned mos_contact_delivered(MosContactPlay *p,const MosContactFrame *f,int slot,
                               MosControllerLine line,unsigned confirmed);
/* Dedicated start/ready/reload branch. Source and visible track bindings
   must be observed independently. No target director or hit events run.
   The presented actor may acknowledge a cue before the first body key.
   If its body is already visible during the source lead-in, require an
   independent target draw observation. This never authorizes a draw. */
typedef struct {
 MosWearer owner;
 uint64_t playback;
 int fromRow,toRow,fromStage,toStage,fromForm,toForm;
 int lastSource,lastTarget;
 uint64_t due;
 MosFormPlayback lines;
} MosBranchPlay;
MosBranchPlay mos_branch_open(const MosBodyFrame *frame);
int mos_branch_time(const MosBranchPlay *p,const MosBodyFrame *frame);
MosBodyPose mos_branch_at(const MosBranchPlay *p,const MosBodyFrame *frame);
int mos_branch_confirm(const MosBranchPlay *p,const MosBodyFrame *frame);
uint64_t mos_branch_update(MosBranchPlay *p,const MosBodyFrame *frame);
MosControllerLine mos_branch_line(const MosBranchPlay *p,const MosBodyFrame *frame,int slot);
unsigned mos_branch_delivered(MosBranchPlay *p,const MosBodyFrame *frame,int slot,
                              MosControllerLine line,unsigned confirmed);
/* Source clip stays in control of the linked scene. Asset IDs are local to
   the declared bundle. Feed observations for this wearer's renderer only. */
typedef struct {
 MosClipEvent source;
 const char *sourceDigest,*targetDigest,*targetModel;
 int64_t sourceTimeline;
} MosLinkSegment;
typedef struct {
 MosWearer owner;
 uint64_t playback;
 int presented,form;
 const void *first;
} MosLinkPlan;
typedef struct {
 MosLinkSegment segment;
 int64_t animator,track,animation;
 int timeMicros;
} MosLinkObservation;
typedef struct {
 const char *animation;
 int64_t animatorId,timelineId,trackId,animationId;
 int positionMicros,untilMicros;
 MosLinkPlan plan;
 const void *window;
} MosLinkSample;
MosLinkPlan mos_link_open(MosStage visible,MosLinkSegment segment);
MosLinkSample mos_link_at(MosLinkPlan plan,MosStage visible,MosLinkObservation live);
/* Never hide the original before this exact sampled skill sprite is confirmed. */
int mos_link_drawable(MosLinkPlan plan,MosStage visible,MosLinkObservation live,
                      MosLinkSample sampled,int64_t spriteId);
/* Authored scenes keep their original playback, grab, camera, partners and
   speech. Pass an actual source frame with one live output and the selected
   appearance's bundle identities. The result only proposes a sprite for the
   wearer's body. Never start a donor timeline or infer sound delivery from it.
   Confirm independently observed output before considering a frame replaced. */
typedef struct {
 MosStage from,visible;
 MosBodyObservation source;
 MosTrackActivity active;
 const char *targetDigest,*targetShared;
} MosSceneObservation;
typedef struct {
 MosWearer owner;
 uint64_t playback;
 int sourceStage,targetStage,detail,part,timeMicros;
 int64_t animator,renderer,sprite;
} MosSceneImage;
MosSceneImage mos_story_scene_at(const MosSceneObservation *o);
int mos_story_scene_confirm(const MosSceneObservation *o,MosSceneImage observed);
/* Owner thread. One cursor per source playback, in place of dispatching
   the source marker directly. Use the actual source event, report only
   channels successfully delivered, keep all other channels untouched. */
typedef struct {
 MosFormPlayback original;
 int targetStage;
 unsigned delivered;
 const void *cue;
} MosSceneSpeech;
typedef struct {
 MosControllerLine line;
 uint32_t guid[4];
} MosSceneLine;
MosSceneSpeech mos_scene_speech_open(const MosSceneObservation *o);
MosSceneLine mos_scene_speech_line(const MosSceneSpeech *p,const MosSceneObservation *o,
 MosSceneImage seen,MosFormEvent event);
unsigned mos_scene_speech_delivered(MosSceneSpeech *p,const MosSceneObservation *o,
 MosSceneImage seen,MosFormEvent event,MosSceneLine line,unsigned confirmed);
/* For a story target and an exact source-only contact with no ordinary
   source clock. Use only with a visible actor and a verified marker.
   Return to the original on gaps or missing evidence. No combat or audio. */
typedef struct {MosBodyFollow follow;int row,duration;} MosStoryContact;
MosStoryContact mos_story_contact_open(const MosContactFrame *f,int order,int coins,const int *counts,
 const uint32_t *allowed,const uint32_t *ready,const char *digest,const char *shared,const uint32_t *bound);
MosStoryPose mos_story_contact_at(const MosStoryContact *p,const MosContactFrame *f);
int mos_story_contact_confirm(const MosStoryContact *p,const MosContactFrame *f,
 const MosTrackActivity *activity,const MosNodePose *pose);

/* Static accessory and body layers on the observed source clock. No target
   timeline is started. requested=0 follows the source skill, otherwise it
   names an explicitly selected visual group. variant is supplied by the
   displayed costume (bit 0 alternate head, bit 1 alternate torso). Never
   infer anatomy from combat HP. Unknown variant is -1. */
typedef struct {
 MosStage from,visible;
 MosBodyObservation source;
 const char *model,*digest;
 int64_t root,animator,renderer;
 int requested,variant;
} MosSwitchInput;
typedef struct {
 MosBodyPose body;
 const int64_t *roots; /* sorted active pose GameObject IDs */
 int rootCount;
 uint64_t visible;
} MosSwitchImage;
typedef struct {
 MosWearer owner;
 uint64_t playback;
 int presented,form,detail,part,micros;
 int64_t root,animator,renderer,animation;
 const int64_t *roots;
 int rootCount;
 const MosBodyLayer *layers;
 int layerCount;
 uint64_t visible;
 int primaryHidden,exclusive; /* no other costume poses or idle layers visible */
} MosSwitchDraw;
MosSwitchImage mos_switch_at(const MosSwitchInput *in);
int mos_switch_confirm(const MosSwitchInput *in,const MosSwitchDraw *actual);

/* A single picture selector for multi-root poses and actor controller clips.
   A zero controller selects only the switch path. Other values must identify
   the actual root controller. No transitions, scene callbacks or audio events
   are to be played. Sample the original local clip's transforms and sprites
   together. Visual scope only. An explicit group must be an exact match. */
typedef struct {MosSwitchInput actor;int64_t controller;} MosCostumeInput;
typedef struct {
 MosSwitchImage image;
 int64_t controller;
 uint32_t state;
 int requestedTier,clipTier; /* selected state may be an alias of clipTier */
} MosCostumePicture;
typedef struct {
 MosSwitchDraw actor;
 int64_t controller;
 uint32_t state;
 int localClipEvaluated; /* matched clip at this clock, including transform curves */
} MosCostumeDraw;
MosCostumePicture mos_costume_at(const MosCostumeInput *in);
int mos_costume_confirm(const MosCostumeInput *in,const MosCostumeDraw *observed);

/* An observed player action and an independently bound displayed skeleton.
   Automatic selection follows source tier; explicit physical details never
   silently fall back. order counts actual attacks, not preparation clips. */
typedef struct {
 MosStage from,visible;
 MosBodyObservation source;
 const char *model;
 MosSpineAsset asset;
 int64_t root,appearance,skin,component;
 int requested,order,coins;
} MosSpineInput;
typedef struct {
 const char *animation,*timeline;
 int64_t timelineId,track,clip,reference;
 int detail,part,layer,localMicros,referenceOverridesLabel;
} MosSpinePicture;
typedef struct {
 MosWearer owner;
 uint64_t playback;
 int presented,form;
 int64_t root,appearance,skin,component,skeleton,phase;
 MosSpinePicture picture;
 int visible,exclusive,outputs;
} MosSpineDraw;
/* Sample only the local skeleton animation. The source continues to own its
   events and clock. Neither function starts or grants a playable timeline. */
MosSpinePicture mos_spine_follow_at(const MosSpineInput *in);
int mos_spine_follow_confirm(const MosSpineInput *in,const MosSpineDraw *actual);
/* For single moving parts only, reserve a continuous visible interval
   per distinct pose. step is a verified upper bound on source-time
   between frames in microseconds, fixed for a playback. Discard on
   slowdown, seek or speed change. The old switch API uses 33334 us.
   Multi-root curve sampling does not use the step. */
MosSwitchImage mos_switch_at_step(const MosSwitchInput *in,int step);
int mos_switch_confirm_step(const MosSwitchInput *in,const MosSwitchDraw *actual,int step);

/* Supplementary costume cues on one selected physical part. Never start a
   timeline or suppress a body from these observations. Local object IDs
   belong to the verified bundle. Each playback owns one zeroed cursor. */
typedef struct {
 int64_t track,clip,target,actor;
 int start,end,once;
} MosAccentEffect;
typedef struct {
 MosStage from,visible;
 MosBodyObservation source;
 const char *model,*digest;
 int64_t root,appearance,director,timeline;
 int detail,part;
} MosAccentInput;
typedef struct {
 const void *slot;
 MosWearer owner;
 uint64_t playback;
 int sourceStage,stage,sourceForm,detail,part;
 int64_t sourceTimeline,sourceAnimator;
 int last,elapsed,closed,sourceTime;
 unsigned crossedVoice;
 uint32_t active;
 unsigned delivered[2];
} MosAccentCursor;
typedef struct {
 const MosAccentEffect *effects;
 int count,micros;
 uint32_t active,entered,ended,skipped;
 /* Subset of skipped, one-shot effects crossed within a continuous
    source step of at most 33334 us. Never start a sustained cue late. */
 uint32_t pulses;
 const char *frontSkin;
} MosAccentView;
typedef struct {
 MosWearer wearer;
 uint64_t playback;
 int stage,time,visible,exclusive;
 int64_t root,timeline;
 /* controller, front then back (skin, animation component, renderer,
    skeleton asset, object). Read each from the current displayed pair. */
 int64_t pair[11];
 const char *frontSkin,*backSkin;
 int frontApplied,backApplied;
} MosAccentDraw;
MosAccentView mos_accent_step(MosAccentCursor *cursor,const MosAccentInput *in);
int mos_accent_confirm(const MosAccentCursor *cursor,const MosAccentInput *in,const MosAccentDraw *seen);
MosSceneLine mos_accent_line(const MosAccentCursor *cursor,const MosAccentInput *in,const MosAccentDraw *seen,int slot);
unsigned mos_accent_delivered(MosAccentCursor *cursor,const MosAccentInput *in,const MosAccentDraw *seen,int slot,
                              MosSceneLine line,unsigned confirmed);
/* Return active cues exactly once. The owner restores its saved front
   skin only if the same wearer, stage and playback still own the view. */
uint32_t mos_accent_close(MosAccentCursor *cursor,MosWearer owner,uint64_t playback,int stage);
#endif
