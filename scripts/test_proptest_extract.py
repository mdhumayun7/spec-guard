import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from proptest_extract import extract_test

a = "```python\ndef execute_test(image_patch):\n    assert image_patch.exists(\"dog\")\n```\nThis test checks the dog."
assert extract_test(a) == 'def execute_test(image_patch):\n    assert image_patch.exists("dog")\n', repr(extract_test(a))
b = "def execute_test(image_patch):\n    assert image_patch.exists(\"cat\")\n\n# Expression: next\ndef execute_test(x):\n    pass\n"
assert extract_test(b) == 'def execute_test(image_patch):\n    assert image_patch.exists("cat")\n', repr(extract_test(b))
assert extract_test("no function here") is None and extract_test("") is None
c = "def execute_test(image_patch):\n    if image_patch.exists(\"a\"):\n\n        assert True\nprint(1)"
assert extract_test(c).endswith("assert True\n"), repr(extract_test(c))
print("PROPTEST EXTRACT TESTS PASSED")
