# Real house fronts and hills for the sample (26 Dec)
From the root of claude/project-thread-z0k7n3 (made on 46417282, applies on 141a67a7):

    git apply --index tools/game/real_street/for_z0k7n3.patch
    mkdir -p game/public/foot/hills && cp tools/game/real_street/hills.ktx2 game/public/foot/hills/ && cp tools/game/real_street/detail.ktx2 game/public/street/

detail.ktx2 and baked.ts belong together: never one without the other. How it works: tools/game/walkstreet/README.md, last section.

# The church, ivy, softer grass (26 Dec, second round)
On top of the above, made on z0k7n3 7619bf23: `git apply --index tools/game/real_street/church_for_z0k7n3.patch` (holds the church's five files too).
