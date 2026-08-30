"""commitlens core tests — fixtures are real unified-diff fragments."""

import unittest

from commitlens import core


FEAT_DIFF = """\
diff --git a/src/server.py b/src/server.py
new file mode 100644
--- /dev/null
+++ b/src/server.py
@@ -0,0 +1,5 @@
+import socket
+
+def start_server(port):
+    s = socket.socket()
+    s.bind((HOST, port))
"""

FIX_DIFF = """\
diff --git a/src/cache.py b/src/cache.py
--- a/src/cache.py
+++ b/src/cache.py
@@ -12,7 +12,7 @@ def get(key):
-    return self.store[key]
+    return self.store.get(key)  # fix KeyError crash
"""

TESTS_DIFF = """\
diff --git a/tests/test_cache.py b/tests/test_cache.py
new file mode 100644
--- /dev/null
+++ b/tests/test_cache.py
@@ -0,0 +1,3 @@
+def test_cache_hit():
+    assert get("a") == 1
"""

DOCS_DIFF = """\
diff --git a/README.md b/README.md
--- a/README.md
+++ b/README.md
@@ -1,3 +1,5 @@
+# project
+usage notes here
"""

CONFIG_DIFF = """\
diff --git a/package.json b/package.json
--- a/package.json
+++ b/package.json
@@ -1,3 +1,4 @@
+  "scripts": { "build": "tsc" }
"""


class ParseTests(unittest.TestCase):
    def test_counts_adds_and_removes(self):
        files = core.parse_diff(FIX_DIFF)
        self.assertEqual(len(files), 1)
        self.assertEqual(files[0].path, "src/cache.py")
        self.assertEqual(files[0].added, 1)
        self.assertEqual(files[0].removed, 1)

    def test_detects_new_file(self):
        files = core.parse_diff(FEAT_DIFF)
        self.assertTrue(files[0].is_new)

    def test_multiple_files(self):
        diff = FEAT_DIFF + TESTS_DIFF
        files = core.parse_diff(diff)
        self.assertEqual(len(files), 2)


class ClassifyTests(unittest.TestCase):
    def test_new_file_with_definition_is_feat(self):
        self.assertEqual(core.classify(core.parse_diff(FEAT_DIFF)), "feat")

    def test_fix_hint_is_fix(self):
        self.assertEqual(core.classify(core.parse_diff(FIX_DIFF)), "fix")

    def test_tests_only_is_test(self):
        self.assertEqual(core.classify(core.parse_diff(TESTS_DIFF)), "test")

    def test_docs_only_is_docs(self):
        self.assertEqual(core.classify(core.parse_diff(DOCS_DIFF)), "docs")

    def test_config_only_is_chore(self):
        self.assertEqual(core.classify(core.parse_diff(CONFIG_DIFF)), "chore")

    def test_empty_is_chore(self):
        self.assertEqual(core.classify([]), "chore")


class SubjectTests(unittest.TestCase):
    def test_single_new_file(self):
        a = core.analyze(FEAT_DIFF)
        self.assertEqual(a.subject, "add server.py")

    def test_scope_from_shared_top_dir(self):
        a = core.analyze(FIX_DIFF)
        self.assertEqual(a.scope, "src")

    def test_message_format(self):
        a = core.analyze(FEAT_DIFF)
        self.assertTrue(a.message.startswith("feat(src): add server.py"))
        self.assertIn("- src/server.py (new): +5 -0", a.message)

    def test_multi_file_subject(self):
        diff = FEAT_DIFF + CONFIG_DIFF.replace("a/package.json", "a/app.json").replace(
            "b/package.json", "b/app.json")
        a = core.analyze(diff)
        self.assertIn("2 files", a.subject)


if __name__ == "__main__":
    unittest.main()
