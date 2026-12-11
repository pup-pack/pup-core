# Repository and Filesystem Safety

This page explains the repository and file checks provided by `pup-core`.
It is for developers calling the library from Python code.

The functions can identify a Git repository, find files Git tracks,
check whether a path stays inside a repository, and measure file sizes.
They do not modify or delete files.

## Choosing Functions

Some inspection functions gather whatever information is available.
For example, `detect_repository` can describe a project folder even when
it is not a Git repository.
That is useful when missing Git information does not prevent the rest of the work.

Other functions require a definite answer.
The strict functions report an error when they cannot establish the required facts.
The word **strict** refers to this difference in failure handling.

Choose the function when writing the Python code that needs the information.

| What the code needs to know                                           | Function to call                           |
| --------------------------------------------------------------------- | ------------------------------------------ |
| What project is in this folder? Git is optional.                      | `inspect.detect.detect_repository`         |
| What Git information is available? Missing information is acceptable. | `inspect.git.inspect_git`                  |
| Is this exact folder a valid Git repository root?                     | `inspect.git_strict.inspect_repository`    |
| Which Git repository contains this file or folder?                    | `inspect.discover.detect_git_repository`   |
| Which paths are recorded by Git?                                      | `inspect.git_strict.inspect_tracked_paths` |
| Which repositories are beneath this folder?                           | `inspect.discover.discover_repositories`   |

All module names in this page are under `pup_core`.

## Finding a Repository

`inspect_repository(root)` checks the exact folder supplied.
It rejects an ordinary folder or a subfolder of a repository.
It returns a `GitRepository` record with the repository root and Git metadata locations.

`detect_git_repository(start)` searches upward from a file or folder
and verifies the nearest repository it finds.
If one repository is inside another, it returns the inner repository.
An ordinary folder outside any repository produces `RepositoryDetectionError`.
Invalid or unavailable Git information produces `GitInspectionError`.

Both support normal repositories and Git worktrees.
A Git worktree is an additional working folder managed by the same Git repository.
Bare repositories, which contain Git data without a working folder,
are not accepted as working-tree roots.

`discover_repositories(root)` searches downward and returns repositories
in a consistent order, together with errors and skipped links.
It stops searching inside a repository once it reaches that repository's boundary.
Invalid `.git` markers also stop descent and are reported as errors.
Failures in one folder do not prevent searching independent folders.

Discovery does not follow symbolic links or Windows directory junctions.
These are filesystem links that can lead to a different location.
A linked search root or linked ancestor is an error.
An empty repository list with no errors means the search succeeded and found none.
The function returns information; it does not print messages.

## Checking Tracked Files

`inspect_tracked_paths(root)` reads two sources:

- **Index:** Git's current staging information, including newly staged files.
- **HEAD:** the files in the current commit.

It returns a `TrackedPaths` record.
`index_paths` and `head_paths` keep those sources separate.
`protected_paths` includes paths from either source.

Checking both matters when a deletion has been staged.
A file may no longer be in the index but still belong to the current commit.
The combined result continues to identify that path even if the file
has been recreated on disk.

The record provides three functions:

| Method                              | Meaning                                                          |
| ----------------------------------- | ---------------------------------------------------------------- |
| `is_tracked("reports/results.csv")` | Is this exact path in the index?                                 |
| `contains_tracked("reports")`       | Does this folder contain index or current-commit paths?          |
| `intersects("reports")`             | Does this target equal, contain, or sit inside a protected path? |

The comparisons use path components: `site` does not match `site-backup`.
A submodule entry also identifies the contents beneath that submodule as protected.
The submodule's own index is not inspected.

A new repository with no commits can legitimately have an empty HEAD result.
Unreadable or invalid Git information produces an exception instead.
These results do not cover every historical commit, other branches, stashes,
or files that Git has never tracked.

Git filenames are read without splitting on spaces or newlines.
Returned sets contain exact repository-relative strings, preserving filename spelling.
Queries accept strings or native `Path` values.
Matching ignores case by default to avoid missing matches on case-insensitive disks.
Use `case_sensitive=True` only when the filesystem is known to distinguish case.
This does not model every filesystem's Unicode or filename alias rules.

## Checking Path Before Changing Files

`safe_repo_path(root, relative_path)` is the existing general-purpose helper.
It resolves the path and rejects a result outside the repository.
It still permits the root itself, navigation such as `folder/../file`,
and links that resolve inside the repository.

`strict_repo_path(root, relative_path)` adds checks for operations that need
more restrictive boundaries.
It rejects absolute or ambiguous drive paths, parent-directory traversal,
the repository root itself, Git metadata, links, junctions,
and paths entering a nested repository.
It checks the original path before resolving it.
Missing final paths are allowed.
Failures raise `UnsafePathError` with a reason.

Checking a directory's path does not check everything inside it.
`validate_tree_boundaries(directory)` also inspects its contents.
It rejects nested repository metadata, links, special files,
and content that could not be inspected completely.
It returns the inspected entries so other functions can reuse them.

These checks establish path boundaries only.
They do not decide whether a file is disposable or whether a caller
is authorized to change it.

## Measuring File Size

`walk_tree(path)` inspects a file or directory without following links or junctions.
It returns a `TraversalResult`: entries, errors, and skipped items.
Entry paths are relative to the inspected root; `.` represents that root.

`measure_logical_size(path)` measures a file or directory.
It can also accept an existing `TraversalResult`, avoiding a second walk
through the same files.
Its result distinguishes a measured zero from an unknown total:

| Field               | Meaning                                                                                 |
| ------------------- | --------------------------------------------------------------------------------------- |
| `logical_bytes`     | Total bytes, or `None` when the measurement is incomplete.                              |
| `known_bytes`       | Bytes successfully measured; an incomplete subtotal is not a total.                     |
| `unknown_entries`   | Unmeasured entries and inspection failures. An inaccessible folder may hide many files. |
| `errors`, `skipped` | Details explaining what could not be measured.                                          |

Empty files and empty directories have a known size of zero.
Linked content and special files are not measured and make the total unknown.
Independent files continue to be inspected after a failure.
Each call measures one root; totals from overlapping roots must not be added blindly.

Logical size means file length, not disk space that would be freed.
Two hard-link names are counted separately even though they share storage.
Sparse files and filesystem compression can also make physical storage
smaller than logical file length.

## Failure Handling and Limits

Strict Git inspection uses argument lists, preserves command failure information,
and applies a 30-second timeout per command.
It removes inherited `GIT_*` environment settings that could redirect inspection
to another repository or index.
Optional locks, lazy object fetching, replacement objects,
and filesystem monitor hooks are disabled.
Git's on-disk configuration and ownership checks still apply.
The reported working-tree root must match the requested root.

These are observations of files and Git state at the time of inspection.
Another process can change them afterward.
Code that is about to modify files must refresh the relevant checks
and handle errors instead of treating them as a successful safety check.
Path checks alone cannot guarantee safety against concurrent file or link replacement.
They do not bypass filesystem permissions or isolate untrusted processes.
