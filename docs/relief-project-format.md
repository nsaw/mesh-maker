# Procedural relief project format

`.mcproject` version 1 contains procedural Voronoi relief only. It does not promise to reconstruct images, imported relief masters or Drape figures. Those source kinds are rejected explicitly. This core has no file controls or site editor yet.

The root object contains exactly `format`, `version`, `kind`, `generation`, `params`, `query` and `sites`. The identifiers are `meshcraft-project`, version `1` and kind `procedural-voronoi-relief`. `generation` must equal the application's current generation payload version. Unsupported versions fail rather than loading under changed noise semantics.

`params` contains every generation request field except runtime `reliefRevision` and the separately stored `reliefSites`. It includes actual resolution, seed, dimensions, stock, smoothing and watertight state. Numbers are finite and bounded by the format's explicit parameter table. Booleans and enums retain their types. A numeric negative zero uses the string marker `-0`, decoded only in a numeric field. Unknown, missing, coercible or silently clamped values are not accepted.

`query` records the producer's effective metric and warp, with implementation identity `meshcraft-relief-query/1`. Parsed values must exactly match the production descriptor for the saved parameters. Any change to the Simplex/warp algorithm must advance this identity as well as the generation version. This descriptor is an owner-query contract, not a certificate that a warped cell graph can be exported.

`sites` stores a count, base64 `xyFloat64LE` coordinates, strictly increasing uint32 stable IDs, binary pin flags and the original pre-cap count. Coordinates use explicit little-endian IEEE Float64 bytes, preserving negative zero and every retained bit. The maximum count is 4096. Existing coincident producer sites retain distinct IDs and order, with lower-ID ownership at ties; validation reports their count and never merges them. Manual move/add rejects a newly coincident coordinate. Pinning belongs to each site, so a newly added unpinned site can follow polar sites in ID order. Retained site IDs never change when another site is erased.

Documents are limited to 1,000,000 encoded bytes and 4,194,304 generation nodes. A source beyond the node limit must use a smaller requested grid before saving this format. Approximate share links have a separate 1000-site policy and are not implemented by this core. Project files are lossless.

Frozen-site queries bound bucket allocation and empty-bucket searches by the retained population, including tightly clustered, sparse, collinear and coincident coordinates. This changes indexing work without moving sites or changing distance arithmetic and lower-ID ties. Dynamic procedural placement retains its original spacing while its population grows.

Published producer snapshots retain private arrays and return copies to readers. History retains its own detached documents, so editing a returned copy or transferring its buffers cannot mutate a checkpoint. One gesture creates one undo checkpoint; the history keeps at most 50. Cancel restores the preceding document and retires the intermediate revision. Undo, redo and accepted import receive fresh monotonic revisions.

Import parses and validates into detached data, awaits a supplied asynchronous geometry preflight, then checks the captured revision before replacing source settings/sites in one history operation. Invalid, failed or superseded imports leave the active source and history unchanged. Browser callers must provide a worker preflight rather than run heavy generation on the main thread. `preflightReliefProject` is a synchronous Node helper for validation. Save captures both bytes and revision, and only a matching completion may clear dirty.

No third-party persistence or geometry code was copied for this format. `npm run test:relief-project` checks its codec, producer identity, history, stale-import, buffer ownership and native class parity contracts. Full editor, link and graph/DXF acceptance remains part of later Slice 8 work.
