# engdracor-ext — corpus refinement log

A record of the work done on the corpus in `tei/` and the tooling around it, in
December 2026. Written to be readable without opening any of the code.

The corpus is **271 eighteenth-century English plays**, converted from LION /
ProQuest and ECCO sources, being prepared for submission to
[DraCor](https://dracor.org). **89 distinct authors.**

---

## 1. The tools

Three of these live in `scripts/`, alongside the conversion and metadata code.

### `scripts/dracor-check.html` — offline quality control

A single HTML file, about 1 MB, that opens in any browser and needs no server
and no internet connection. Drop one or more TEI files onto it and each is
checked three ways:

1. **Readable XML** — can the file be parsed at all.
2. **Encoding** — mistakes made while encoding the play: a forgotten
   attribute, an empty speech, a speaker who appears in no cast list, a
   leftover editorial placeholder. 37 rules. The schema cannot see any of these.
3. **Schema** — the official DraCor RELAX NG schema. This runs libxml2
   compiled to WebAssembly and embedded in the page, so validation is the same
   engine oXygen would use, running locally.

Findings are sorted into four levels so that non-compliant-but-loadable files
can be told apart from genuinely broken ones:

| Level | Meaning |
|---|---|
| **Blocker** | DraCor cannot ingest the file, or the play arrives broken |
| **Important** | It loads, but metadata, the network or the statistics come out wrong |
| **Tolerable** | A deviation from DraCor conventions that stops nothing |
| **Note** | Cosmetic |

A source view lets you click any reported line number, land on it, edit in
place and re-check without re-uploading. Reports export as Markdown.

The schema is fetched once from dracor.org and kept in the browser, so the
tool keeps working offline afterwards.

### `scripts/cast_list_editor_for_engdracor.html` — cast list work

Side-by-side editing of `listPerson`, the `castList` and the speakers found in
the text. Improvements made this month:

- **Clear all** — empties `listPerson` in one step, for the cases where the
  automatically generated entries are wrong wholesale and it is faster to
  rebuild from the castList. `@who` attributes in the text are deliberately
  left alone, so every speaker then shows as unmatched.
- **Duplicate detection** — plays with 40+ characters made it easy to add the
  same person twice. Two entries now count as the same character when their
  names or ids match once case, spaces and punctuation are ignored, so
  "ANNA.", "Anna" and "anna" are recognised as one person. Adding a duplicate
  prompts and offers to jump to the existing entry; insisting creates a
  *distinct* id, never a repeated one. Duplicates already in a file are
  flagged with an amber badge and a one-click merge that moves every `@who`
  across.
- **Type-to-search** — each unmatched speaker's character picker has a search
  box, so assigning a speaker in a 40-character play no longer means scrolling.
  Pressing Enter on a single match assigns it.

A full audit of the editor fixed eight bugs, the most serious being that
**downloaded files silently lost their XML declaration** — the code checked
whether the output already began with `<?xml`, which it always did, because
DraCor files start with `<?xml-model …?>`.

### `scripts/convert_to_dracor.py` — source conversion

See section 4 for the corrections applied to it.

---

## 2. What was changed in the corpus

### 17 December — language declaration

`xml:lang` was added to the root element of all 271 files.

**This was later found to be partly wrong and has since been corrected.** See
section 3.

### 17 December — `rowe-ulysses.xml`

Found not to be well-formed: a `<personGrp>` opened on line 67 was closed with
`</person>` on line 70. Pre-existing, not caused by any of this work. Fixed by
hand. All 271 files now parse.

### 18 December — official DraCor migrations

Four migration stylesheets from the
[dracor-schema](https://github.com/dracor-org/dracor-schema) repository were
run over the whole corpus. These are written and maintained by the DraCor
team, so using them is safer than writing equivalents:

| Migration | Effect |
|---|---|
| `001-licence` | `<licence><ab>CC BY 4.0</ab><ref …/></licence>` collapsed to `<licence target="…">CC BY 4.0</licence>` |
| `002-title-type-main` | `<title type="main">Cato</title>` → `<title>Cato</title>` |
| `003-xml-lang` | `xml:lang="eng"` → `xml:lang="en"` |
| `005-standoff` | the play's dates moved from `<standOff>` into `<sourceDesc>` |

`004-sourcedesc` was also run but changed nothing: it only dissolves an
`originalSource` nested inside a `digitalSource`, and at that point the corpus
had no `originalSource` at all. That was itself the problem, corrected on 29
December.

The `005-standoff` change matters most. The DraCor API reads the print year
from `sourceDesc/listEvent/event[@type="print"]/@when`. The dates were in
`<standOff>`, which the schema deprecated — so the year was present but not
where the API looks.

Line endings were preserved deliberately, so that the change shows as roughly
24 lines per file rather than a whole-file rewrite.

### 18 December — identifiers and speaker pointers

Two mechanical fixes, both checked against the schema's own rules first:

- **64 character identifiers** in 23 files began with a digit
  (`2nd_servant`), which is not a legal XML name and breaks the schema rule
  `particdesc_person_id_format`. Renamed to the form the cast editor uses
  (`servant-2nd`), with every `@who`, `@ref`, `@corresp` and `@sameAs`
  pointing at them rewritten to match.
- **16 malformed `@who` values** — doubled hashes, missing hashes,
  comma-separated lists. A value like `who="#a,#b"` passes a casual glance but
  resolves to nothing, because the schema tokenises on whitespace only.

### 18 December — genre

235 files were given a `<textClass>`, built from the `genre` column of
`corpus_metadata.csv`, which had the information all along.

- **196 files** carry a normalised `<classCode scheme="http://www.wikidata.org/entity/">`
  — 114 comedy (`Q40831`), 82 tragedy (`Q80930`). This is the only genre
  markup the DraCor API actually evaluates.
- **39 files** (farce, drama) carry a `<term type="genreTitle">` and *no*
  classCode. DraCor normalises only four genres — comedy, tragedy,
  tragicomedy, satyr play — so forcing farce into one of them would be a false
  claim. These show as unclassified, which is accurate.
- **36 skipped**: 35 where the CSV says `nan`, plus
  `whitehead-creusa-queen-of-athens`, which is absent from the CSV. For most of
  the 35 the subtitle names the genre in words, so they can be filled in later.

### 19 December — cast lists completed, all blockers cleared

Ten files carried every blocking problem in the corpus. All ten were resolved.

**`goldsmith-the-good-naturd-man`** had an empty `listPerson` against 731
speeches that already carried a correct `@who`. The 16 speaking characters were
written in, named after the speaker labels, with gender taken from the
castList's own `MEN.` / `WOMEN.` headings. One id, `#servant`, turned out to
cover two people: the stage directions distinguish `Enter FRENCH SERVANT`
(Lofty's man, one speech) from `Enter SERVANT` (Honeywood's, four), so it was
split into `#servant` and `#french-servant`. Three castList entries had their
`<role>` and `<actor>` the wrong way round — the actor's name in `role` and the
character in `actor` — and were swapped back.

**`hawkins-henry-and-rosamond`** had three `listPerson` entries that matched
nothing: they used a different id scheme from the text (`king_henry_ll`, with
an OCR `ll` for `II`, against the text's `k-henry`). Those were removed and the
list rebuilt from the 13 ids the text actually uses, named from the castList
since the speaker labels there are abbreviations (`K. HENRY.`, `SURRY.`). Six
speeches had no `@who`; all six were resolved from stage directions.

**Six further files** had speeches pointing at characters that were never
listed: an Officer, a Servant, a Serjeant and an Attorney among them. Most were
simply added. Three cases needed a decision:

- `trusler-the-country-election` had eight speeches attributed to a literal
  `#disambiguate` placeholder. Seven are crowd cheers and went to the existing
  `#mob` group; one, labelled "Sir HARRY, WEALTHY, and QUIRK", became a genuine
  three-speaker line.
- `sheridan-the-rivals` has eleven speeches in its verse prologue, a dialogue
  between a Serjeant at Law and an Attorney. They are paratext, not dramatis
  personae, and appear in no castList. They were nonetheless added as
  characters, on the understanding that they will show in DraCor with no
  speeches and no network connections, because the API counts segments and
  co-presence from `<body>` only.
- `dennis-liberty-asserted` had three speeches labelled `Mel.` and `Mele.`
  The scene's stage direction lists who is present — "Zephario, Ulamar,
  Beaufort. 1 Emb. 2 Emb." — and no Mel is among them, so these are the French
  ambassadors. Which of the two was not recoverable: the ambassadors elsewhere
  are labelled `1. Emb.` / `2. Emb.` with a numeral and `<hi>` markup, while
  these are plain, so the print genuinely uses a different designation here.
  `Mel.` was assigned to the first ambassador and `Mele.` to the second, read
  from the scene's alternation. That one attribution is an inference.

**Result: zero blockers across all 271 files.** Every play could be ingested
into DraCor as it stands.

| | 18 December | 19 December |
|---|---|---|
| Blockers | 1,142 in 10 files | **0** |
| Important | 1,005 | 991 |
| Tolerable | 1,203 | 695 |
| Notes | 326 | 326 |

### 19 December — speaker assignment and author identifiers

**Author Wikidata ids.** `scripts/viaf_to_wikidata.ipynb` resolved the 89 distinct
authors against Wikidata through their VIAF ids and wrote the results into
270 of the 271 files. 80 authors matched exactly on VIAF; 5 fell through to a
name search and 3 more to a search after a lookup error, all confirmed by hand
in `author_wikidata.csv`. Three of those had a corrupt VIAF id in the source
data (`-2147483648`, an integer overflow): Richard Glover, John O'Keeffe and
Frederick Reynolds.

**Speakers.** `scripts/assign_speakers.html` — a browser tool that shows each
unassigned speech inside its scene, pre-fills the speaker where the governing
stage direction names exactly one character, and exports the decisions as a
CSV the notebook applies — was used to work through the backlog.

**539 speeches in 136 files were assigned, and 31 characters added.** The
checker's count of speeches without a speaker fell from 695 to 156. Of the
assignments made where the stage direction named exactly one character, 298
followed that reading and 18 deliberately departed from it — correctly, on
inspection: a direction such as "Turning to Pistol" names who is being
addressed, not who speaks, and "Enter Sir WHIFFLING, speaking to FINESSE"
means Whiffling speaks.

**Prologues and epilogues were deliberately left unassigned** unless the text
names the speaker. 133 of the 156 remaining speeches are paratext on that
policy. The reasoning: prologue and epilogue speakers are not dramatis
personae, they are usually identified only by the actor ("Spoken by Mrs.
Oldfield"), and giving them `@who` would require inventing characters who
appear in no cast list and who would show in DraCor with no speeches and no
network connections, since the API counts segments and co-presence from
`<body>` only. This is a defensible position rather than a settled one, and
worth raising with the DraCor team: spoken prologues recur throughout any
corpus of this period, and the schema has no established way to encode their
speakers.

The remaining 23 are 10 songs and choruses, 7 speeches with no stage direction
at all, and 6 where the stage direction names the whole company.

### 21 December — follow-ups from the audit

Four corrections, each a targeted edit leaving the rest of the file untouched:

- **Eleven collective characters became `<personGrp>`** — Voices, Musicians,
  Hunters, Counsellors, Soldiers, Priests, Roman Soldiers, Chorus Female
  Slaves, and the Chorus in three further plays. They had been added as
  `<person>`, which would have counted each chorus as one individual in the
  character list and the network.
- **`apotechary` corrected to `apothecary`** in `kenrick-fun` — the
  identifier, the name and the one `@who` pointing at it. The play's own stage
  direction reads "Enter an Apothecary."
- **"Demon Of Revenge" and "Genius Of Caucasus"** lost their capitalised
  preposition. Both came from the assignment tool, which builds a display name
  by title-casing the identifier.
- **The Macaroni is now MALE**, a macaroni being by definition a fashionable
  young man.

Still outstanding from the audit: `bickerstaff-the-modern-poetasters` has no
author Wikidata id, because its forename field reads "Isaac, Jun." and the
comma defeated both the VIAF lookup and the name search. Only the characters
added in December were checked for the `person`/`personGrp` distinction, so
older collectives may still be encoded as individuals.

---

### 22–29 December — the speaker-pointer audit

The largest single correction so far: **3,369 speeches across 27 plays were
pointing at the wrong character.** The dialogue read correctly in every one of
them, because only the invisible `@who` attribute was wrong.

**How they were found.** Reading 271 plays was not an option, so the audit
looked for files contradicting themselves. The core test compares each
`<speaker>` label against the `persName` its `@who` resolves to and asks
whether the label could plausibly be a short form of that name: `Miran.` can
be Miranda, but not Scentwell. On its own this produces far too many false
alarms, so a flag was only treated as evidence when exactly one other cast
member fitted the label, and the strongest cases were those where the
character currently holding the label also spoke correctly elsewhere under a
different one — `patch` speaking as both `Patch` ×73 and `Marpl` ×112, while
`marplot` had a single speech.

Every file was then reviewed individually, as a table of all its labels, their
pointers and the names they land on, before anything was changed. Each
decision was applied by a script matching on the exact speaker label plus the
current identifier, re-parsing the file afterwards and preserving its line
endings.

**What the errors look like.** They are not scattered typos. Every wrong
pointer resolves to a real character in the same file, the correct character
is usually left with no speeches at all, and in the worst files every label is
displaced at once — in `cumberland-the-battle-of-hastings` all 501 speeches,
with Edgar Atheling, Siffric and Sabina silent while Reginald spoke as King,
Duncan, Siffric and Harold in turn. The signature is confusable name prefixes:
EDGAR/EDWIN/EDWINA, ANT/ANTE/ANTI, Marpl/Marp, Mrs. Rack/Miss Ogle. Plays
whose characters have distinct names are almost all clean. This is the
footprint of an automated matching step that resolved ties consistently
wrongly and was never checked per file, not of hand-encoding.

**A second, separate fault surfaced while reviewing the cast lists.** In the
LION source, actor and role names sit on one line — `Mrs. CLIVE  Mrs.
Heidelberg`, `MRS. DAVENPORT  MRS. BUCKRAM` — and seven `listPerson` entries
had been built from the actor's name instead of the character's. Mrs. Clive,
Miss Pope, Mrs. Hopkins, Mrs. Oldfield and Mrs. Davenport were actresses, not
characters. Two were empty and removed; the rest were renamed to the roles
they played.

**The changes, by kind:**

- **3,369 `@who` pointers** corrected across 27 plays, the largest being
  `cumberland-the-battle-of-hastings` (501), `centlivre-the-artifice` (402),
  `centlivre-the-busie-body` (378) and `cumberland-false-impressions` (344).
- **31 characters added** that the printed cast list names but `listPerson`
  omitted — among them Antenor in `centlivre-the-cruel-gift`, Siffric and
  Sabina in `cumberland-the-battle-of-hastings`, Trueman in
  `colman-the-clandestine-marriage`, and Alderman Credulous and Lucy in
  `centlivre-the-gotham-election`, neither of whom appears in the cast list at
  all.
- **Seven actor-name entries** corrected or removed, as above.
- **Five empty duplicate entries** deleted. The clearest was
  `lillo-the-london-merchant`, where the entry named `barnwell` — which the
  cast list defines as "Barnwell, Uncle to George" — held the nephew's 120
  speeches, including his uncle's murder, while `george_barnwell` and `uncle`
  both sat at zero.
- **Four sex corrections**: Miss Crotchet, Lady Clara Modish, Mrs. Ormond and
  two Maids were MALE; Earling, an attorney, was FEMALE; Polly, a daughter,
  was MALE.
- **One author identifier corrected.** `Q513170` is George Colman the Younger,
  and was attached to all three Colman plays. *The Clandestine Marriage*
  (1766) is by the Elder, `Q898147` — which matches the VIAF id already in the
  file.
- **Four multi-speaker pointers** for lines spoken by several characters at
  once, and **twelve epilogue pointers stripped** in
  `holcroft-hes-much-to-blame`, where the performers appear under their own
  names and had been linked to the roles they played.
- **Three markup repairs**: a speech of Colonel Britton's in
  `centlivre-the-wonder` split across two `<sp>` elements with its first word
  "Madam," taken for the speaker label; `Manet Rich.` encoded as a speaker
  rather than a stage direction in `cibber-an-historical-tragedy`; and
  `Omn.` in `centlivre-the-artifice`, three characters laughing together,
  parked on a `#disambiguate` placeholder pending a decision.

**Two faults in the audit's own logic were found and fixed mid-way**, both
after the first set of results had already been presented:

- A one- or two-letter token in a character's name matched any label beginning
  with that letter, so `Dr. Caius's Man` absorbed `Slen` through the stray `s`
  in "Caius's". Six proposals rested on it.
- Stripping titles before matching made `Miss Lamb` a plausible short form of
  `Mr. Lambton` — erasing exactly the distinction that mattered. The rule now
  strips titles for the name comparison but treats a clash of gendered titles
  as disqualifying.

A broader lesson sits behind both: the first report of this audit claimed 82
high-confidence errors, and re-testing reduced that to 14 well-evidenced ones.
The matcher's own verdict was not evidence; the file contradicting itself was.

---

### 29 December — metadata, formatting, and the last blocker

**The source description was mislabelled in every file.** The `<bibl>` in
`sourceDesc` carried `type="digitalSource"`, but its content — title, author,
"printed for J. Tonson", London, 1713 — describes the eighteenth-century
print, not a digital resource. DraCor treats the original source as
mandatory, so the corpus had it in 0 of 271 files while the information sat
there under the wrong label. The attribute is now `originalSource` in all
271, and the `<name>` holding the title became `<title level="a">` so the API
exposes it. Nothing was moved or rewritten.

Beforehand the citations were cleaned of the MARC punctuation they had
inherited from the catalogue records — `London :`, `printed for J. Tonson,`,
`1713.` — which the API would otherwise publish verbatim as the values of
`originalSourcePubPlace`, `originalSourcePublisher` and `originalSourceYear`.
Three publishers keep a final stop because it belongs to the abbreviation
("T. Becket and Co."). The contribution date in `publicationStmt` was left
alone.

**There is still no digital source.** It needs a `<ref target="…">` pointing
at the digitised document, and no such URL exists anywhere in the corpus —
only Gale document numbers in `biblFull` (`GaleDocNo`, `DocNo`,
`ImageSetID`). The guidelines explicitly discourage linking to a collection's
homepage instead. This is worth one question to the DraCor team, since every
ECCO-derived corpus faces it.

**`listPerson` was unreadable in most files.** 232 files had cast entries run
together with no line break between them, 2,791 joins in all, and in the
worst cases the entire element sat on a single line. The entries proved
perfectly uniform — 3,968 of them, each with exactly an `xml:id`, a
`persName` and a `sex`, and nothing else inside `listPerson` — so they could
be reflowed safely. 266 files were rewritten to one entry per line in the
indentation the corpus already used elsewhere. The script rebuilt only
whitespace and asserted the parsed entries were identical before and after.
This changes nothing DraCor ingests; it makes the files readable and makes
`git diff` useful for future cast work.

**The last unresolved pointers are gone.** The three `Omn.` speeches in
`centlivre-the-artifice` — "Ha, ha, ha, ha!" — had been parked on a
`#disambiguate` placeholder, which resolved to nothing and so blocked
ingestion. Reading the final scene's entrances and exits gives a different
company for each laugh: ten characters at the first, twelve after Fainwell
and Sam come in, and twelve again at the third, where Sir Philip has just
left and Tally has arrived. Each speech now carries a `@who` listing exactly
the characters on stage. The third is the best check on the reconstruction:
the company is laughing at Sir Philip's parting line, so he cannot be among
them.

**A merged speech in `okeeffe-the-world-in-a-village`** held one speech from
Allbut and one from his wife in a single `<sp>`, with a speaker label lost
somewhere in the encoding. Allbut reads his verse; the second half addresses
"Mr. Allbut" and orders the cook, and Mrs. Allbut uses the same formula — "I
desire, Mr. Allbut, you'll …" — a few lines later, while Allbut answers her
order with "No, my love, we've company to-morrow". The element was split at
the dash between them. No speaker labels were added: the printed page
probably has them, but inventing text the file does not contain is a
different kind of change from repairing a boundary.

**Five collectives became `<personGrp>`** — the Chorus in
`townley-high-life-below-stairs`, the Chorus of Bards in
`reed-madrigal-and-trulletta`, and the mute Conspirators, Footmen and
Watchmen in three further plays. This completes the sweep begun on 21
December, which had covered only the characters added that month. A first
attempt flagged 95 candidates, almost all of them English surnames ending in
*s* — Roberts, Perkins, Hastings, Careless — so the test was replaced with an
explicit vocabulary of collective nouns. Of the 21 it then found, most were
individuals (a single Guard, a Leader of the Mountaineers, One of the Crowd)
and were left alone. One, `gentlemen` in `theobald-double-falshood`, speaks
throughout as singular "Gent.", so its name rather than its element is wrong.

**Two long-standing open items turned out not to be defects.**

- *The genre gap.* 75 files have no normalised genre, not the 36 recorded
  earlier. But DraCor normalises only Comedy, Tragedy, Tragicomedy and Satyr
  play, and the gap is 32 farces, 7 dramas and 35 plays with no genre in the
  metadata — none of which has a code to receive. The guidelines are explicit
  that a `classCode` should be omitted where no normalised genre applies.
  Nothing to fix.
- *The missing author identifier.* `bickerstaff-the-modern-poetasters` was
  the only file without an author Wikidata id, and this is correct. The play
  was printed in 1721 "by Isaac Bickerstaff, jun. Esq;", which the ESTC
  records as a pseudonym. Isaac Bickerstaffe the dramatist, who holds the id
  used in the other two Bickerstaff plays, was born in the 1730s. Assigning
  him would have merged two different people — the same trap as the two
  George Colmans.

---

### 30 December — repository layout and identifiers

Housekeeping, and the one change that makes everything above reviewable.

**Line endings.** The corpus had been committed with Unix line endings but
written back with Windows ones by the conversion script, so `git diff`
reported every file as wholly rewritten: 891,098 insertions against 882,412
deletions, which is the entire corpus twice over and tells a reviewer
nothing. Converting the 249 affected files to LF reduced the same diff to
**23,422 insertions** — the actual work of this month, readable at last. A
`.gitattributes` now pins `tei/*.xml` to LF so the drift cannot return.
`old-tei/`, `corpus.xml` and `corpus_metadata.csv` are marked `-text`: they
were committed *with* CRLF and are consistent with it, so a blanket rule
would have churned 108 files nobody has touched.

**Layout.** The eight code files — the converter, the checker, the cast-list
editor, the speaker-assignment tools and the metadata scripts — moved into
`scripts/`. The four already tracked moved with `git mv`, so their history
follows them. Two spent working files, `speeches_todo.csv` and
`pass1_soliloquies.csv`, were deleted; `author_wikidata.csv` was kept, since
it records which identifier was chosen for each of the 89 authors and why
that mattered for the Cibbers and the Colmans. A `.gitignore` now excludes
`backup/` (43 MB), `.ipynb_checkpoints/`, `.claude/` and `Claude outputs/`.

**Identifiers.** Every file had carried `xml:id="placeholder-id"` since
conversion. The 271 plays now have `eng000755` through `eng001025`, assigned
in alphabetical order of filename. Worth confirming with the DraCor team that
this range was allocated to this corpus and that they do not assign the
sequence themselves on ingest; regenerating it is a one-line change.

**Four small flagged items were settled**, three by correction and one by
deciding to leave it alone:

- `manager_s_servant` and `servant` in `colman-new-hay-at-the-old-market` were
  one role. The printed cast lists only "MANAGER's SERVANT", and the ten
  SERVANT speeches happen in the manager's office. Merged.
- `gentlemen` in `theobald-double-falshood` speaks throughout as a singular
  "Gent.", so the name was wrong rather than the element: now Gentleman. The
  stage directions have both "Enter Julio, and Two Gentlemen" and "Enters
  Gentleman", so two or three distinct figures are still conflated under one
  identifier; separating them needs a reading of the scene.
- The Miller in `centlivre-the-gotham-election` is named in the text — "Enter
  Boy with Drink on one side, and Tolefree the Miller on t'other" — so his
  `persName` is now Tolefree, which also matches his `Tole` speech prefix.
- **The sixty stray quotation marks in `cobb-the-first-floor` are not an OCR
  fault and were left alone.** They open speech prefixes — `"Whim.`, `"Monf.`
  — and eleven of the twenty-four runs close with a matching quotation mark at
  the end of the last speech. This is the eighteenth-century playbook
  convention of marking passages omissible in performance with inverted commas
  in the margin. Stripping them would have deleted evidence about the text.
  Encoding them properly, rather than leaving them inside `<speaker>`, is an
  editorial question rather than a mechanical fix.

---

### 30 December — author identifiers

Two faults in the `<author>` element, one visible and one not.

**The display name contained the identifier.** The VIAF `<idno>` had been
nested *inside* `<persName>`, so the normalised text content of the name —
which is what a reader and the API both see — came out as "Rowe Nicholas
19751395". DraCor's own encoding, and its exemplum in the schema
documentation, put the identifiers beside `<persName>`, not within it. All
271 author elements were rebuilt accordingly. No name text was altered; the
script asserted that every name constituent and every identifier survived
unchanged.

While doing so, a second non-conformance in the same element was corrected:
all 270 Wikidata identifiers carried
`xml:base="http://www.wikidata.org/entity/"`, where the schema documentation
states that in DraCor `xml:base` "is only used on the element `idno` that
contains the corpus name in the corpus.xml". The content was already a bare
QID, which is what the schema's own constraint requires, so dropping the
attribute lost nothing.

The author element now reads:

```xml
<author>
 <persName>
  <surname>Addison</surname>
  <forename>Joseph</forename>
 </persName>
 <idno type="VIAF">7413288</idno>
 <idno type="wikidata">Q206384</idno>
</author>
```

**Sixteen VIAF identifiers were corrupt**, reading `-2147483648` across three
authors. That number is `INT32_MIN`, and the reason is now clear: VIAF issues
long cluster identifiers alongside short ones, and two of these three authors
have identifiers of twenty and twenty-one digits. Read into a signed 32-bit
field, they overflow to exactly that value. The correct identifiers were
recovered through each author's Wikidata QID, which is the safer key — the
same precaution that caught the two George Colmans sharing one identifier:

| Author | Wikidata | VIAF | Files |
|---|---|---|---|
| John O'Keeffe, 1747–1833 | Q6250929 | 78145067061566630171 | 11 |
| Frederick Reynolds, 1764–1841 | Q5497124 | 256149196531574792215 | 2 |
| Richard Glover, 1712–1785 | Q337600 | 7400223 | 3 |

Two caveats. Glover does not fit the pattern: 7400223 sits well inside a
32-bit integer and cannot have overflowed, so the source probably held one of
the other VIAF clusters Wikidata records for him. The identifier used here is
the one VIAF itself links back to Q337600, verifiable in both directions, but
it may not be the value that was originally there. And Reynolds has a decoy:
one reference work gives him VIAF 15607478, but that cluster is a bare
"Reynolds, Frederick" with no dates and no works, and is a different man.

Worth following up: if a 32-bit field somewhere in the extraction pipeline
mangled these, it may have mangled other long identifiers silently. Nothing
else in the corpus shows the signature, but the metadata scripts are the
place to look.

---

## 3. Corrections to earlier decisions

Three decisions made early were later checked against the actual DraCor
standard — the schema source on GitHub, and a reference play from GerDraCor —
and turned out to be wrong. They are recorded here because the corpus passed
through the wrong state.

**`xml:lang="eng"` on the root element.** Wrong in three ways. The current
code is the two-letter `en`, not `eng`. The guidelines put the attribute on
`<text>`, not the root, because on the root it also covers the `teiHeader`,
which is in English whatever the play is. And **235 of the 271 files already
had `xml:lang="en"` on `<text>`** — correct code, correct place — so the edit
was redundant for most of the corpus. Nothing broke, because the `<text>`
declaration takes precedence, but the code has since been corrected to `en` by
migration 003. 36 files still declare the language only on the root; that is
the discouraged form rather than an error, and the checker now reports it as a
note.

**The play dates were never missing.** An early report said all 271 files
lacked a date. They did not — the dates were in `<standOff>`, and the checker
was looking for `<date type="print">` in the header, which is an older
convention. The real problem was different and smaller: the dates were in a
deprecated location. Fixed by migration 005.

**The genre was never missing either.** An early report listed "271 genre
judgements" as human work. In fact `corpus_metadata.csv` in this repository
already had a genre for 270 of the 271 plays, and 239 subtitles name the genre
in words. It was a scripted job, not a research job.

The common thread: each of these came from trusting the checker's own rules
instead of the published standard. The rules have since been corrected.

---

## 4. Corrections to the tools

### Checker rules

Five rules were producing false positives, all now fixed against the schema:

- **`hdr.title`** demanded `type="main"`, which the standard *removed*. The
  main title is now the first `<title>` that is not `type="sub"`. A lingering
  `type="main"` is reported as a warning.
- **`hdr.subtitle`** complained about every untyped title. It now mirrors the
  schema rule: only when there are several untyped titles and none is marked
  as the subtitle.
- **`hdr.date`** looked in the header. It now reads
  `sourceDesc/listEvent/event[@type]`, and separately flags dates still sitting
  in the deprecated `<standOff>`.
- **`doc.lang`** demanded `xml:lang` on the root, the very placement the
  guidelines discourage. It now accepts the attribute on `<text>` or any
  ancestor of `<body>`, or a `<langUsage>` declaration, and warns about
  retired three-letter codes.
- **`ph.words`** read Roman numerals as unfinished edits: 46 of its 47 "XXX"
  hits were imprint dates like `M.DCC.LXXXVII`. It now skips a hit that sits
  inside a Roman-numeral run.

### Converter

`scripts/convert_to_dracor.py` had been producing files that needed migrating the
moment they were made. Fixed:

- **Titles were lost entirely.** The converter only kept a `<title>` that
  already had a `@type`, and LION sources do not type their titles — so every
  output file was named `surname-untitled.xml` and had an empty `titleStmt`.
  It now keeps every title, treats the first as the main title and the rest as
  subtitles, and strips a trailing edition year (`The family legend (1851)`).
- **The source description was empty.** The converter only read a structured
  `<biblFull>`, which LION files do not have; theirs is a single `<bibl>`
  holding a citation string. A parser now splits that string into author,
  title, container, publisher, place and date, and the verbatim citation is
  always preserved in a `<note type="citation">` so nothing is lost even when
  the parsing guesses wrong.
- **`@who` never matched the cast list.** Two functions normalised speaker
  labels differently, so `1st. High.` produced `who="#1st high."` against
  `xml:id="high-1st"`. Every multi-word or numbered speaker was affected — over
  a hundred broken references in a single play.
- Main titles no longer get `type="main"`; the language is written as `en` on
  `<text>`; the dates go into `sourceDesc/listEvent` instead of `<standOff>`;
  the digital source uses `<ref target="…">` instead of the deprecated
  `<name>` plus `<idno type="URL">`; and titles inside a `<bibl>` use `@level`
  rather than `@type`.

---

## 5. Where the corpus stands

All 271 files parse, and **none has a blocking problem**. The whole corpus
could be ingested as it stands. A structural check over all 271 files reports
no duplicate identifiers, no identifier breaking the DraCor format rule, no
character without a `@sex` value, **no unresolved `@who` at all**, and an
`originalSource` in every file.

| | |
|---|---|
| Blockers | 0 |
| Important | 452 |
| Tolerable | 688 |
| Notes | 326 |

### Still to do

Nothing blocking remains. What follows affects metadata quality, not ingestion.

**168 speeches still have no `@who`**, down from 695; the twelve added since
are the epilogue of `holcroft-hes-much-to-blame`, where the performers speak
as themselves. 133 are prologue and
epilogue speeches left unassigned on purpose (see above); the rest are 10
songs, 7 speeches with no governing stage direction, and 6 whose stage
direction names the entire company.

**`bickerstaff-the-modern-poetasters` has no author Wikidata id**, and this
is correct rather than a gap: the 1721 author "Isaac Bickerstaff, jun." is a
pseudonym, not the dramatist of the other two Bickerstaff plays. Resolved 29
December; see that entry.

**Collectives are now all `<personGrp>`.** The eleven corrected on 21
December covered only the characters added that month; the sweep was completed
on 29 December with five more. Resolved.

**187 speaker labels differ from their own `persName` by a character or two**
across 101 files — `Athelwold`/`Athelworld`, `ETHELBERTA`/`Etherberta`,
`DU-CHESNE`/`Du-chense`. The `@who` is correct in each case; one of the two
spellings is wrong. These were deliberately not corrected: DraCor transcribes
its source faithfully, so a misspelling in the printed original belongs in
`<speaker>` and only the `persName` should be normalised, and telling the two
apart needs the facsimiles. The candidates are listed in `label_typos.csv`.

**Four smaller items left open deliberately:** `manager_s_servant` and
`servant` in `colman-new-hay-at-the-old-market` are probably one role; about
sixty speaker labels in `cobb-the-first-floor` carry a stray leading
quotation mark, an OCR artefact in the label text only; the Miller in
`centlivre-the-gotham-election` is addressed throughout as Tolefree, which
his `persName` does not record; and `gentlemen` in
`theobald-double-falshood` speaks as a singular "Gent." and should probably
be named Gentleman.

**No digital source.** `originalSource` is now in all 271 files, but
`digitalSource` is in none, because no URL for the ECCO/Gale digitisation
exists anywhere in the data. See the 29 December entry; this needs a decision
with the DraCor team.

**`carey-liberty-chastised` carries 23 speeches in `<back>`** that repeat two
scenes from the play "rendered into intelligible English". They now have
speaker pointers. Harmless for DraCor, which reads only `<body>`, but the text
is duplicated.

**Author Wikidata ids are done**: 270 of 271 files carry one, the exception
being the pseudonymous 1721 Bickerstaff above. `scripts/viaf_to_wikidata.ipynb`
resolved the 89 authors against Wikidata via their VIAF ids, writing them to
`author_wikidata.csv` for review before insertion. Three authors' VIAF ids were corrupt
in the source data (`-2147483648`, an integer overflow) — Richard Glover, John
O'Keeffe and Frederick Reynolds, 16 files in all — and were repaired on 30
December; see that entry. The review step was
not optional: matching by surname alone merges Colley and Theophilus Cibber,
father and son, and the two George Colmans were in fact found sharing one id on
29 December.

**`bibl type="originalSource"` is done**: present in all 271 files since 29
December. The information had been there all along, mislabelled as
`digitalSource`. The revised converter already builds it correctly for new
files.

**Smaller items:** 72 cast members who never speak across 48 files (some are
legitimate mute roles), 2 empty speeches and 23 containing only a stage
direction. The genre gap and the `xml:id="placeholder-id"` are both resolved —
see the 29 and 30 December entries.

**The line-ending mismatch is resolved**, on 30 December; see that entry.
