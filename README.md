# Demo: Squashing Hunks with jj-squash-hunk.nvim

## Setup

- Neovim >= 0.12, jj on your PATH.
- A Jujutsu repo with uncommitted changes in @, so there are hunks to squash.
- Install the plugin. The examples below use "gs" as the keybinding for both
  | normal and visual mode.

## Scenario 1: Squash the hunk under the cursor with the command

Situation: You're reviewing your diff. The cursor is inside a hunk that
belongs in the parent change.

Action:
:JJSquashHunk

Result: The hunk overlapping the cursor line moves from @ into @-. All other
hunks stay in @ as work in progress.

## Scenario 2: Squash the hunk under the cursor with a keybinding

Situation: Same as above, but you want to stay in the flow.

Action: Put the cursor inside the target hunk and press, in normal mode:
<leader>ga

Result: Identical to :JJSquashHunk. The hunk under the cursor is squashed
into @- with one keystroke.

## Scenario 3: Squash multiple hunks with visual mode

Situation: You've reviewed two separate hunks and want both in @- at once.

Action:

1. Enter visual mode.
2. Select the lines covering both hunks.
3. Press:
   <leader>ga
   or run:
   :'<,'>JJSquashHunk

Result: Every hunk overlapping the selection is moved into @-. Hunks outside
the selection stay untouched in @.

## Summary

| Approach         | Command / Key            | Scope                       |
| ---------------- | ------------------------ | --------------------------- |
| Direct command   | :JJSquashHunk            | Hunk under cursor           |
| Keybinding       | <leader>ga(normal mode)  | Hunk under cursor           |
| Visual selection | <leader>ga (visual mode) | Hunks overlapping selection |
|                  | or :'<,'>JJSquashHunk    |                             |

Core workflow: review a hunk -> squash it into @- -> keep the rest as WIP
in @, without leaving Neovim.
