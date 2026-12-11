# Design skills (load automatically in every Claude session on this repo)

Installed Dec 11, 2026 with `npx -y skills add <repo> -a claude-code -y`, then trimmed.

| Skill folder(s) | Nickname | From |
|---|---|---|
| frontend-design | Fresh Look Designer | anthropics/skills |
| design-taste-frontend | Taste Check | Leonxlnx/taste-skill (stock photos removed) |
| impeccable | Design Scanner | pbakaus/impeccable |
| ui-ux-pro-max | Design Encyclopedia | nextlevelbuilder/ui-ux-pro-max-skill |
| gsap-* (6) | Scroll Animator | greensock/gsap-skills (React parts left out) |
| emil-design-eng, review-animations, animation-performance | Smooth Feel Coach | emilkowalski/skills (core 3 of 20) |
| threejs-* (6) | 3D Builder | cloudai-x/threejs-skills (core 6 of 11) |
| high-end-site | High-End Site Process | Nodefront's own: intake to launch, step by step |

Left out: ThreeUI (MengTo/threeui no longer installs: no valid SKILL.md, and it needs React) and Meng To's Skills (~250 recipes).

## Impeccable `detect` in a fresh thread
No separate install. The first run downloads its engine to `~/.impeccable` (a few seconds):

    sh .claude/skills/impeccable/scripts/impeccable detect index.html

If that download is ever blocked, use `npx -y impeccable detect index.html` instead.

To update a skill: rerun the install command above in an empty folder and copy the folder back in.
