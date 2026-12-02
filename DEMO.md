# Demo walkthrough

A screen recording of the app is saved as `demo-walkthrough.mp4` in the project
root. It is intentionally **not committed to git** (upload it to Drive/YouTube
for submission).

## What the recording shows

| Scene | Role | Action |
|---|---|---|
| 1 | Admin | Sign in as `asrith@gmail.com` |
| 2 | Admin | Dashboard with the six stat cards |
| 3 | Admin | Create the project "Acme Website Redesign" |
| 4 | Admin | Add `bob@example.com` as a member |
| 5 | Admin | Create a task with only a title |
| 6 | Admin | Try to complete it -> denied: description, assignee and due date required |
| 7 | Admin | Fill the fields, complete it, timestamp appears |
| 8 | Admin | Dashboard statistics update |
| 9 | Admin | Search / filter tasks |
| 10 | Admin | Delete a **todo** task as owner |
| 11 | Admin | An **in-progress** task has no delete panel |
| 12 | Member (bob) | Opens the project: no Add or Delete controls |
| 13 | Outsider (carol) | Direct project URL -> "You must be a member of this project to view it"; project absent from her list |

## Credentials used

| User | Email | Password |
|---|---|---|
| Admin | `asrith@gmail.com` | `asrith@11` |
| Member | `bob@example.com` | `Password123!` |
| Outsider | `carol@example.com` | `Password123!` |

## Upload to Google Drive

1. Open https://drive.google.com
2. **New -> File upload** (or drag the file into the browser).
3. Select `C:\Users\asrit\project-management-platform\demo-walkthrough.mp4`.
4. After upload, right-click the file -> **Share** -> **Copy link**.
5. Choose "Anyone with the link" if the reviewer needs access.

## Re-record with your own voiceover (optional)

Start the app, then use any screen recorder (Windows: **Win+G**, or OBS Studio)
and follow the scene table above. The login page is at http://localhost:3000.
