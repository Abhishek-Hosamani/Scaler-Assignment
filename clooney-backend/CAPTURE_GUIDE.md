# How to Capture Asana APIs - Step by Step Guide

## Current Situation
Your current HAR file only has **3 infrastructure endpoints** (session management, metrics).
We need **30-50 actual API endpoints** for Tasks, Projects, Workspaces, etc.

---

## Method 1: Manual Capture (Easiest - 10 minutes)

### Step 1: Open Asana in Chrome
1. Go to https://app.asana.com
2. Log in to your account
3. Wait for the page to fully load

### Step 2: Open DevTools
1. Press **F12** (or Right-click → Inspect)
2. Click on **Network** tab
3. **IMPORTANT:** Click the filter icon and select **Fetch/XHR** only
4. **Clear** existing logs (trash icon)

### Step 3: Perform These Actions (CHECK EACH ONE)

**Home Page:**
- [ ] Click on "Home" in sidebar
- [ ] Wait 3 seconds
- [ ] Scroll down the home page

**Tasks:**
- [ ] Click "My Tasks" in sidebar
- [ ] Wait for tasks to load
- [ ] Click on an existing task (opens detail panel)
- [ ] **Create a new task:**
  - Click "+ Add task" button
  - Enter task name: "Test API Capture Task"
  - Add description: "Testing API capture"
  - Set due date
  - Click "Create" or press Enter
- [ ] **Edit the task you just created:**
  - Change the name
  - Update description
  - Change due date
- [ ] Mark task as complete (checkbox)
- [ ] Mark it as incomplete again
- [ ] **Add a subtask:**
  - Click on your task
  - Look for "Add subtask" option
  - Create a subtask
- [ ] **Add a comment:**
  - In task detail, find comment box
  - Type a comment: "Test comment"
  - Post it

**Projects:**
- [ ] Click "Projects" in sidebar or browse icon
- [ ] Click on an existing project (or create one)
- [ ] **Create a new project:**
  - Click "+ New Project" or similar
  - Name it: "Test Project"
  - Choose list/board view
  - Create it
- [ ] **View project details:**
  - Click on the project you created
  - Wait for it to load
- [ ] **Add task to project:**
  - In project view, add a task
  - OR drag existing task to project
- [ ] **Create sections (if in list view):**
  - Add a section like "To Do", "In Progress"

**Additional Actions (Optional but helpful):**
- [ ] Create a tag and apply it to a task
- [ ] @mention yourself in a comment
- [ ] View team/workspace settings
- [ ] Search for a task

### Step 4: Export HAR File
1. In DevTools Network tab, you should see many requests
2. **Filter check:** Look for URLs containing `/api/1.0/` - these are the ones we need!
3. Right-click anywhere in the Network tab
4. Select **"Save all as HAR with content"**
5. Save as `asana-comprehensive.har` in the project root

### Step 5: Verify
Before closing, check if you see URLs like:
- ✅ `/api/1.0/tasks`
- ✅ `/api/1.0/projects`
- ✅ `/api/1.0/workspaces`

If you see these, you're good! If not, repeat Step 3.

---

## Method 2: Automated Capture with Playwright (Advanced)

I'll create a script that does this automatically.

---

## Method 3: Use Asana's Public API Directly

If HAR capture is difficult, we can use Asana's documented API:
- https://developers.asana.com/docs/asana

I can generate the backend based on their official API docs.

---

## What You Should See

**Good HAR file has:**
```
✅ GET /api/1.0/users/me
✅ GET /api/1.0/workspaces
✅ GET /api/1.0/tasks?workspace=xxx
✅ POST /api/1.0/tasks
✅ PUT /api/1.0/tasks/{id}
✅ GET /api/1.0/projects
✅ POST /api/1.0/projects
✅ GET /api/1.0/tasks/{id}/subtasks
✅ POST /api/1.0/tasks/{id}/stories
```

**Bad HAR file has (what you currently have):**
```
❌ /-/has_single_session_and_domain
❌ /app/asana/-/log_pageload_perf_metrics
❌ /release
❌ *.js, *.css, *.png files
```

---

## Troubleshooting

**Q: I don't see /api/1.0/ URLs**
A: Make sure you're:
- Actually performing actions (creating tasks, etc.)
- Using the Asana WEB APP, not mobile app
- Looking at Fetch/XHR filter in Network tab

**Q: Too many requests, can't find API calls**
A:
- Click "Fetch/XHR" filter at the top of Network tab
- Type "api" in the filter box
- Sort by Name column

**Q: Asana is too slow/I don't have premium**
A: That's okay! Even free accounts can create tasks and projects.

---

## After Capturing

1. Save the new HAR file as `asana-comprehensive.har`
2. Run the analyzer:
   ```bash
   python agents/discovery/har_analyzer.py asana-comprehensive.har -o workspace/api_catalog
   ```
3. Check the output for 20+ endpoints

---

## Quick Test

After capturing, run this to see how many API endpoints you got:

```bash
python -c "import json; har = json.load(open('asana-comprehensive.har')); apis = [e for e in har['log']['entries'] if '/api/1.0/' in e['request']['url']]; print(f'Captured {len(apis)} API endpoints')"
```

**Target:** 20+ API endpoints
**Good:** 30+ API endpoints
**Excellent:** 50+ API endpoints
