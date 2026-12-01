# Editing a source-backed short

Fireship describes recording narration in small pieces, timing graphics to those phrases and revealing selected code. The React short introduces components and moves into a concrete UI example. For a PR, use that compression on one input, one decision and its visible consequence. Use your own phrasing, characters, artwork and audio. [Production breakdown, from 5m35s](https://www.youtube.com/watch?v=N6-Q2dgodLs&t=335s) · [React in 100 Seconds](https://www.youtube.com/watch?v=Tn6-PIqc4UM)

Start where a viewer can see the stakes. Let a recurring detail carry the explanation. For example, an unread counter in a disappearing inbox gives “stop the reactive scope” a visible consequence. A comic can pose the wrong outcome and the next shot can point at the line that prevents it. Revisit the question after the answer. A minute or two usually leaves room for the mechanism and one edge case.

## Storyboard input

Save a UTF-8 JSON object with `schemaVersion: 1`, a `title` and an ordered `shots` array. Put original or appropriately licensed local artwork beside the storyboard. Each shot has a short `title`, a `kind`, an array of spoken English `cues` and at least one captured `evidence` ID. Each cue becomes one timed subtitle of up to two lines. Write in breath groups, pronounce identifiers naturally and show their exact spelling on screen.

| Kind | Additional fields | When to cut to it |
| --- | --- | --- |
| `punch` | `labels` with one to four short phrases | Pose a prediction, flip a before/after state, or reveal the answer. Each cue advances a label, holding the last. |
| `code` | `lines: [start, end]` in the first evidence reference | Show one to five consecutive source lines. The highlight advances by one line per cue. |
| `flow` | `labels` with up to four stages | Follow ownership or control across a boundary. Give each stage a matching cue. |
| `chart` | `bars` with up to four `{ "label": "…", "value": 7 }` entries and a common `unit` | Compare sourced, nonnegative quantities on a shared zero baseline. Give the measurement context in the narration. |
| `image` | `image` with a relative PNG, JPEG or WebP path | Show a comic or analogy. Keep the subject near the center for the wide crop. |

A minimal shot in an authored storyboard might look like this. Replace the illustrative evidence ID with one from the capture.

```json
{
  "schemaVersion": 1,
  "title": "Who owns the counter?",
  "shots": [
    {
      "kind": "flow",
      "title": "When the branch changes",
      "labels": ["Stop scope", "Remove nodes"],
      "cues": ["First, stop the old branch's effects.", "Then its nodes can leave the page."],
      "evidence": ["file-example-head"]
    }
  ]
}
```

Use a diagram when order matters and a chart when magnitude matters. Keep each joke attached to a technical idea the viewer can verify. Include a limit in the narration if the selected example could otherwise imply a benchmark, a guarantee or coverage of the entire PR.
