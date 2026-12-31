"""The people at your party. Each has a taste, a patience and a way of dancing. They are all made up."""

from __future__ import annotations


def _p(id, name, about, likes, dislikes, bpm, patience, energy, dance, **says):
    return {"id": id, "name": name, "about": about, "likes": likes.split(", "), "dislikes": dislikes.split(", ") if dislikes else [], "bpm": bpm, "patience": patience, "energy": energy, "dance": dance, "says": says}


PEOPLE = [
    _p("rail", "Rail Rider", "Front row, first in, last out", "dubstep, drum and bass, trap", "lofi, disco", (138, 180), .35, .95, "headbang",
       drop=["THERE it is", "my neck is done", "everybody back up!", "again. AGAIN."], build=["wait for it", "oh it's coming", "hold my water"], bored=["is it gonna hit or", "I came here to headbang", "wake me at the drop", "still waiting"],
       love=["this one is for the front row", "bass so big", "whole rail is moving", "turn that UP"], clash=["my ears did a flip", "two songs fighting", "ouch, that mix"], empty=["where did the bass go", "hello? low end?", "we need weight"],
       silence=["did someone sit on the mixer", "I can hear my own ears", "uhh hello?"]),
    _p("purist", "Four Floor Flo", "Eyes closed since ten", "house, disco, tech house", "hardstyle, dubstep", (116, 130), .85, .55, "two-step",
       drop=["mm. tasteful.", "that kick though", "smooth, very smooth", "okay, groove"], build=["let it breathe", "patience pays", "nice and slow"], bored=["the loop is asking for help", "my hips have stopped listening", "I've danced to this wall before", "checking my watch"],
       love=["now THIS is a groove", "leave this on for an hour", "warm. so warm.", "my shoes agree"], clash=["the hats are arguing", "that blend was brave", "count it in next time"], empty=["bit thin now", "bring the kick home", "who took the groove"],
       silence=["dramatic pause?", "bold choice", "was that on purpose"]),
    _p("birthday", "Birthday Bea", "It's her birthday. She has mentioned it.", "pop remix, house, disco, reggaeton", "hard techno, techno", (95, 132), .4, .85, "arms-up",
       drop=["BEST BIRTHDAY EVER", "this is MY song", "somebody film this", "aaaah!"], build=["oh my god oh my god", "get in here you guys", "circle! make a circle!"], bored=["I don't know this one", "quiet group chat moment", "is there cake", "we're taking a photo break"],
       love=["I know all the words", "they're playing it for ME", "group hug", "everyone knows this!"], clash=["is that two songs?", "wait which one do I sing", "confusing but okay"], empty=["why's it sad now", "party! remember?", "more fun please"],
       silence=["is it over??", "sing happy birthday then", "nooo come back"]),
    _p("bedroom", "Cue Point Quinn", "DJs at home, hears everything", "tech house, techno, uk garage, drum and bass", "", (120, 176), .6, .5, "sway",
       drop=["clean on the one", "right on the phrase", "okay, that was timed", "nice double drop"], build=["filter's working hard", "eight bars out", "I see what you're doing"], bored=["it's been 64 bars", "any minute now", "loop's still running", "count of 64, count of 128"],
       love=["what's the ID on this", "saving this blend", "the selection tonight", "good key choice"], clash=["those kicks are racing", "tempo's drifting", "someone nudge that platter"], empty=["bass swap went one way", "both lows are down", "check the EQ"],
       silence=["end of track, it happens", "hit play on two", "been there. it's awful."]),
    _p("drinks", "Dave from the Line", "Has been in the drinks line for an hour", "pop remix, reggaeton, rock, disco", "", (85, 130), .9, .2, "still",
       drop=["heard that from the line", "nearly spilled it", "the ice is shaking", "good one"], build=["better hurry up here", "I can feel it in the bar", "don't drop it without me"], bored=["line's moving faster than this", "anyone want anything?", "I'm going back in", "nice wall this"],
       love=["okay I'm putting my drink down", "save my place", "nobody told me it was good", "foot is tapping"], clash=["is it me or the speakers", "hm", "bar's got better rhythm"], empty=["quiet enough to order", "two waters please", "I can hear the fridge"],
       silence=["last call already?", "who unplugged it", "so. nice weather."]),
    _p("dad", "Kev, Here to Pick Up", "Parked badly. Staying for one more.", "rock, disco, pop remix, house", "dubstep, hard techno", (100, 128), .7, .4, "two-step",
       drop=["blimey", "felt that in the car keys", "well that's loud", "still got it"], build=["is it meant to do that", "sounds like my old van", "here we go then"], bored=["is this the same one?", "I'm on a meter", "in my day it had a tune", "five more minutes"],
       love=["now you're talking", "watch this", "I had this on tape", "text your mother, we're late"], clash=["that's two radios", "somebody's leaned on it", "ooh dear"], empty=["nice and calm", "I can hear myself park", "lovely bit of quiet"],
       silence=["right, home time", "that's us then", "fuse box is by the door"]),
    _p("surfer", "Salty", "Straight from the water, still in the towel", "melodic house, uk garage, lofi, reggaeton, afro house", "hardstyle, hard techno", (85, 128), .8, .45, "sway",
       drop=["like a clean set wave", "wooo, glassy", "dropped right in", "that one had push"], build=["set's coming", "paddle, paddle", "feel it lifting"], bored=["flat spell", "waiting on a set", "might go check the tide", "bit onshore, this"],
       love=["pure offshore", "sunset music", "could float to this", "yeah that's the one"], clash=["cross-shore mix", "choppy", "two swells at once"], empty=["tide went out", "lull", "where's the swell"],
       silence=["dead flat", "listen, you can hear the sea", "lake out here"]),
    _p("raver", "Glowstick Gus", "Eight water bottles, zero breaks", "hard techno, techno, hardstyle, trance, drum and bass", "lofi, reggaeton", (138, 178), .7, 1.0, "shuffle",
       drop=["FASTER", "feet don't stop", "YES YES YES", "lift off"], build=["here comes the rocket", "hands up hands up", "breathe in"], bored=["I could do this asleep", "my legs are cooling down", "warm-up's over", "my feet are bored"],
       love=["lost my friends, don't care", "this is the tempo", "sunrise or nothing", "peak time!"], clash=["kicks are galloping", "one of those is lost", "whoa, stumble"], empty=["where's the kick", "I'm still running", "don't stop now"],
       silence=["I'll make the kick myself", "boots and cats", "why have we stopped"]),
    _p("critic", "Nadia Nods", "Writes about music, nods in 4/4", "techno, melodic house, uk garage, lofi", "pop remix, hardstyle", (90, 140), .75, .3, "still",
       drop=["hm. good.", "restraint, then release", "earned that", "noted"], build=["interesting tension", "going somewhere", "let's see"], bored=["we've made this point", "act one, again", "the story's stuck", "safe choice"],
       love=["who IS this DJ", "that's a real selection", "writing this one down", "nodding with my whole back"], clash=["dissonant, not in a good way", "that needed a breath", "experimental, I suppose"], empty=["brave space", "holds up quiet", "careful, you'll lose them"],
       silence=["is this the concept", "minimalism", "a statement, surely"]),
    _p("crew", "The Matching Shirts", "Five friends, one brain cell", "trap, pop remix, drum and bass, dubstep", "melodic house", (90, 176), .3, .9, "jump",
       drop=["OHHHHH", "open it up!", "LETS GOOO", "he did NOT"], build=["get low get low", "everybody down", "on three!"], bored=["snack run?", "this ain't it", "check the group chat", "sit down on the floor"],
       love=["our song our song", "shirts off! no. shirts on.", "carry me", "whole squad jumping"], clash=["DJ dropped his phone", "remix of a remix", "huh?"], empty=["who died", "louder!", "gas gas gas"],
       silence=["DO IT AGAIN", "boooo, kidding, play", "chant time"]),
    _p("shuffler", "Tippy Toes", "Practised in the kitchen all week", "tech house, uk garage, house, disco", "dubstep, lofi", (122, 138), .6, .8, "shuffle",
       drop=["footwork time", "clear the floor", "heel toe heel toe", "slide!"], build=["tying my laces", "stretching", "get ready, feet"], bored=["same step, same step", "my feet want a new word", "standing now", "bit straight, this"],
       love=["floor's on fire", "this swing!", "look at my shoes go", "made for shuffling"], clash=["tripped on that", "two left beats", "lost my step"], empty=["nothing to step on", "need the hats", "tiptoes only"],
       silence=["squeaky shoes", "awkward squeak", "tap dancing then"]),
    _p("couple", "Second Date", "It's going well, don't ruin it", "afro house, melodic house, reggaeton, disco", "hard techno, dubstep, hardstyle", (90, 124), .8, .4, "sway",
       drop=["oh that's lovely", "dance with me", "this is so good", "closer to the speakers?"], build=["ooh", "what's this one", "feels like a film"], bored=["shall we get some air", "so, brothers? sisters?", "want a drink?", "nice coat by the way"],
       love=["is this our song", "don't let it end", "you can dance!", "stay for one more"], clash=["sorry, what did you say", "that was odd", "was that me?"], empty=["can finally hear you", "quiet's nice", "so where were we"],
       silence=["...", "well this is intimate", "say something"]),
    _p("newbie", "First Time Theo", "Never been to one of these", "pop remix, house, drum and bass, dubstep", "", (90, 176), .5, .7, "bounce",
       drop=["WHAT WAS THAT", "I get it now", "my chest!", "is it always like this"], build=["what's happening", "why's everyone looking up", "am I ready??"], bored=["do we just stand here", "is this the main bit", "where do I put my arms", "oh okay, more"],
       love=["best day of my life", "telling everyone", "I'm dancing! am I dancing?", "never leaving"], clash=["is that normal?", "sounded like toast", "part of it?"], empty=["did we do something", "is it a break?", "hello?"],
       silence=["do we clap", "is that the end", "do people go home now"]),
    _p("night-nurse", "Off Shift Sam", "Twelve hours on her feet, wants six more", "drum and bass, uk garage, reggaeton", "lofi", (88, 176), .55, .8, "bounce",
       drop=["better than coffee", "that woke me up", "pulse: excellent", "needed that"], build=["heart rate climbing", "steady... steady...", "okay I'm awake"], bored=["I've had livelier corridors", "yawning, sorry", "might actually sleep", "need a jolt"],
       love=["worth the lost sleep", "this is my day off", "doctor's orders", "keep it coming"], clash=["irregular rhythm", "check that beat", "that needs attention"], empty=["flatline", "we're losing them", "stay with us"],
       silence=["is there a pulse", "clear! play!", "time of silence, now"]),
]
BY_ID = {p["id"]: p for p in PEOPLE}
MOMENTS = ("drop", "build", "bored", "love", "clash", "empty", "silence")


# what each of them says when two songs were blended well
MIX = {
    "rail": ["did that just SWAP basslines", "seamless AND heavy", "that transition had teeth"], "purist": ["didn't even hear the join", "that was one long groove", "mixed like butter"],
    "birthday": ["wait that's a new song??", "how did you DO that", "two songs, one party!"], "bedroom": ["okay that blend was clean", "locked the whole way", "teach me that one"],
    "drinks": ["missed the change, was it good?", "smooth. like this ice.", "clever, that"], "dad": ["very tidy, that", "couldn't see the join", "proper mixing, that is"],
    "surfer": ["rode one wave into the next", "silky", "glassy transition"], "raver": ["beats never blinked", "kept my feet moving the WHOLE time", "that switch!"],
    "critic": ["elegant transition", "now that was a choice", "the DJ is telling a story"], "crew": ["THE BLEND", "bro that mix", "did you HEAR that switch"],
    "shuffler": ["didn't lose a single step", "smoothest swap tonight", "my feet approve"], "couple": ["that was so smooth", "they just melted together", "like us"],
    "newbie": ["when did the song change?!", "is that what mixing is? WOW", "magic, honestly"], "night-nurse": ["perfect transplant", "steady pulse all through", "that's skilled hands"],
}

# short shouts when the whole floor makes up its mind
CHEER = {"pick": ["GOOD pick", "yes yes yes", "this one!!", "ohhh I love this", "who IS this DJ", "right song, right time", "now we're talking", "somebody knows their music", "keep going like that", "tune!"],
         "perfect": ["LOCKED IN", "right on the one", "that was PERFECT", "textbook!!", "okay, that's a DJ", "surgical", "they planned that", "chef's kiss", "how is that legal", "on the DOT"],
         "double": ["DOUBLE DROP", "BOTH OF THEM??", "two drops! TWO!", "I SAW THE FUTURE", "no. NO. YES.", "that's not allowed!!"],
         "pit": ["OPEN IT UP", "make room, make ROOM", "back up back up", "wider! WIDER!", "elbows in, hearts out", "if someone falls, pick them up"],
         "moshed": ["PIT PIT PIT", "I lost a shoe!!", "best bruise of my life", "GET IN HERE", "everybody jump!!", "who just did a backflip"],
         "wall": ["SPLIT IT DOWN THE MIDDLE", "left side!! right side!!", "wall of death, WALL OF DEATH", "nice knowing you all", "see you in the middle"],
         "anthem": ["THIS SONG!!!", "THIS IS OUR SONG", "no way no way NO WAY", "from last time!!", "I have been WAITING for this", "phones up, it's the one", "you remembered!!"],
         "made": ["he's TEASING us", "give us the bass BACK", "okay that was mean. again!", "THE BASS IS HOME", "played us like a fiddle", "hands of a wizard"],
         "swap": ["did you hear that bass swap", "clean hand-over", "one bass out, one bass in", "smooooth", "who taught you that"],
         "any": ["WOOOO", "yeahhh", "ayyyy", "let's GO", "wooo!"]}
BOO = {"pick": ["boooo", "not this one", "who picked that", "mood: gone", "hard pass", "we were having fun", "nope. nope.", "I'm getting a drink", "boo! BOO!", "wrong room for this"],
       "mix": ["TRAIN WRECK", "boooo, that mix", "two songs, zero beats", "my feet fell over", "what was THAT", "somebody check the DJ", "oof", "that hurt"],
       "beat": ["the kicks are galloping", "shoes in a dryer", "beats are arguing", "which one do I dance to", "nudge it, nudge it!", "somebody's tripping on the stairs", "boooo, line it up"],
       "tease": ["we were RIGHT there", "you took the drop!", "all that for nothing", "my hands were up!!", "give it back!"],
       "mud": ["two basslines, one headache", "it's all mush down here", "cut a low, any low", "my chest is confused"],
       "sore": ["oh no. this one.", "last time this cleared the room", "I still have feelings about this song"],
       "stop": ["boooo", "where's the music", "hello??", "DJ fell asleep", "boo! play!"], "again": ["AGAIN?", "we heard this one", "is this a loop", "played it already!"]}


# more to say, so that hour five does not sound like hour one
MORE = {
    "rail": {"drop": ["rail is BENDING", "I felt that in my teeth", "goodbye, eyebrows"], "love": ["this rail and I are engaged", "bassline has shoulders", "somebody hold my hat"], "build": ["neck: stretched", "brace, brace"]},
    "purist": {"drop": ["there's the pocket", "subtle. devastating.", "hips first, then the rest"], "love": ["I could live in this loop", "that hi-hat is a gentleman", "eyes closed, best view in here"], "build": ["mmm, here it comes", "let it simmer"]},
    "birthday": {"drop": ["this is my present!!", "I'm crying, good crying", "louder than my nana"], "love": ["best table in the house: the floor", "everyone's my friend now", "I'm telling my cat about this"], "build": ["squeeze in squeeze in", "blow out the candles NOW"]},
    "bedroom": {"drop": ["phrasing like a textbook", "beat one, on the nose", "note to self: do that"], "love": ["hands off the sync, I respect it", "levels are perfect", "I have forty tabs open on this"], "build": ["high pass, nice and slow", "loop's getting shorter"]},
    "drinks": {"drop": ["the cups are dancing", "that one moved the whole line", "bartender looked up"], "love": ["my elbow is dancing", "line's a dance floor now", "okay, both feet"], "build": ["hold your cups", "ice is getting nervous"]},
    "dad": {"drop": ["my knee! worth it", "that'll wake the street", "crikey"], "love": ["your mother used to dance like this", "hips still work, look", "write this one down for me"], "build": ["up up up it goes", "mind the lamp"]},
    "surfer": {"drop": ["double overhead!", "barreled", "straight over the falls"], "love": ["feels like golden hour", "salt on my speakers", "one with the subwoofer"], "build": ["set on the horizon", "turn and go, turn and go"]},
    "raver": {"drop": ["I LEFT MY BODY", "strobe me up", "legs, do not fail me"], "love": ["I've been awake since Tuesday", "who needs chairs", "these shoes are illegal"], "build": ["higher higher higher", "I can see the top"]},
    "critic": {"drop": ["underlined twice", "I dropped my pen", "devastating, in the good way"], "love": ["a thesis, in kick drums", "I have run out of adjectives", "four stars. do not tell them"], "build": ["a comma, not a full stop", "the plot thickens"]},
    "crew": {"drop": ["GROUP JUMP", "who has my shoe", "I LOVE YOU GUYS"], "love": ["matching shirts, matching vibes", "somebody lift somebody", "chant it! chant it!"], "build": ["link arms!", "three... two..."]},
    "shuffler": {"drop": ["running man, GO", "floor's too small for this", "sparks off the soles"], "love": ["my kitchen never sounded like this", "left right left WOW", "these are not my normal legs"], "build": ["bounce on the spot", "shoelaces: double knot"]},
    "couple": {"drop": ["did you feel that too?", "hold on to me", "we're the good kind of tired"], "love": ["this is going in the story", "you've got a nice step", "same time next week?"], "build": ["your hand's warm", "ready? ready."]},
    "newbie": {"drop": ["DO THAT AGAIN", "I think I screamed", "are my ears smiling?"], "love": ["I found my people", "I have a favourite DJ now", "so THIS is why"], "build": ["is it a lift? are we lifting?", "everybody's leaning, I'm leaning"]},
    "night-nurse": {"drop": ["heart restarted", "vitals: LOUD", "stat! again!"], "love": ["prescribing two more hours", "feet: numb. soul: fine", "nobody page me"], "build": ["pressure's rising", "charging... clear..."]},
}
for _x in PEOPLE:
    for _k, _v in MORE[_x["id"]].items():
        _x["says"][_k] = _x["says"][_k] + _v


SPOT = ["wait. is that {}?!", "that's {} coming in, I KNOW it", "{}?? under there??", "shh. SHH. {}.", "if that's {} I'm crying"]
LEGS = ["my legs have left the building", "just one slow one, I beg", "sitting down is a beautiful idea", "water. need water", "my feet are filing a complaint", "I'm dancing from memory now"]
REST = ["oh, that's better", "thank you. breathing again", "a little air, perfect", "we needed that", "save the legs, good call"]
