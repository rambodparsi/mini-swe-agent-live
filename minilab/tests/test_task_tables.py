from minilab.scripts.task_tables import patch_scope

PATCH = """diff --git a/pkg/core.py b/pkg/core.py
index 1..2 100644
--- a/pkg/core.py
+++ b/pkg/core.py
@@ -10,3 +10,4 @@ def parse(text):
     x = 1
-    return x
+    y = 2
+    return x + y
@@ -40,2 +41,5 @@ class Reader:
+    def close(self):
+        pass
diff --git a/pkg/new.py b/pkg/new.py
new file mode 100644
--- /dev/null
+++ b/pkg/new.py
@@ -0,0 +1,2 @@
+def helper():
+    return 1
diff --git a/pkg/old.py b/pkg/old.py
deleted file mode 100644
--- a/pkg/old.py
+++ /dev/null
@@ -1,1 +0,0 @@
-OLD = 1
"""


def test_patch_scope_counts_new_and_deleted_files_and_functions():
    s = patch_scope(PATCH)
    assert s["files"] == ["pkg/core.py", "pkg/new.py", "pkg/old.py"]
    assert (s["hunks"], s["added"], s["removed"]) == (4, 6, 2)
    assert s["functions"] == {"pkg/core.py:parse", "pkg/core.py:Reader", "pkg/core.py:close", "pkg/new.py:helper"}
