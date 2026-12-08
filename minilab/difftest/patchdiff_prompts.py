"""PatchDiff's prompts, copied verbatim (github.com/ZJU-CTAG/PatchDiff @0a8ed60, src/llm.py: get_system, get_user_old,
get_user). Kept as Python f-strings, not Jinja, so that the text stays character for character the same; the only
edit is `{" "}` for the two trailing spaces after "patch 1:" and "patch 2:", which editors and hooks strip."""

# fmt: off


def get_system():
    return """\
You are an assistant specializing in software testing. Your task is to generate a Python test file to distinguish two \
patches by testing the specified function. Analyze how changes to the modified function affect the behavior of the \
specified function and create tests accordingly.
"""

def get_user_old(target_file: str, patch_1: str, patch_2: str, example_test: str = None,
             use_func: bool = False):
    return f"""\
Based on the provided code and patch details, carefully analyze the two patches step-by-step to determine if there \
is any semantic difference between them. Use Chain of Thought (CoT) reasoning to walk through your thought process, \
considering the behavior and impact of each patch on the code.
If you identify any differences, create a new test file that passes with one patch but fails with the other. \
The test should differentiate between patches using only assertions, without printing any output. \
In your analysis, be sure to explicitly reason about why each test would behave differently under each patch.
You are encouraged to generate as many test functions as you can in the test file to elicit a distinction.
Note that you should never ask for additional information.
{'Some example test files are provided for you to reference if you are not familiar with the API usage.'
    if example_test is not None else ''}
Here is the information you need to complete this task:

{'Target file' if not use_func else 'Modified functions'}:
{target_file}

Patch 1:
{patch_1}

Patch 2:
{patch_2}
""" + (f"""\

The example test files for reference:
{example_test}
""" if example_test is not None and example_test.strip() else "")



def get_user(target_file: str, patch_1: str, patch_2: str, example_test: str = None,
             public_apis: list[tuple[str, str]] = None, trace_oracle: str = None, trace_model: str = None):
    return f"""\
Based on the provided code and patch details, carefully analyze the two patches step-by-step to determine if there is \
any semantic difference between them. Use Chain of Thought (CoT) reasoning to walk through your thought process, \
analyzing the relationship between the specified function to be tested and the patch modified functions. Investigate \
how the changes made to the modified functions affect the behavior of the specified function to be tested.
Once the relationship and impact are clear, create a new test file that targets the specified function and semantically differentiates \
between the patches (passes with one patch but fails with the other). The test should use only assertions (without printing output) \
and explain why the behavior of the specified function changes under each patch.
You are encouraged to generate as many test functions as you can in the test file to elicit a distinction.
Note that you should never ask for additional information.
{'Some example test files and corresponding call traces are provided for you to understand the system. '
    if example_test is not None else ''}
Here is the information you need to complete this task:
""" + \
(("\nFunctions you should test with:\n\n" +
"\n".join(f"{file} - {func}" for file, func in public_apis) + "\n"
  ) if public_apis is not None else "") + \
f"""
Relevant files:
{target_file}

Patch 1:
{patch_1}

Patch 2:
{patch_2}
""" + (f"""\

The example test files for reference:
{example_test}
""" if example_test is not None and example_test.strip() else "") + (f"""\

The call trace calling {public_apis[0][1]}{" in the example test file" if example_test else ""} after applying patch 1:{" "}
{trace_oracle}
""" if trace_oracle is not None else "")  + (f"""\

The call trace calling {public_apis[0][1]}{" in the example test file" if example_test else ""} after applying patch 2:{" "}
{trace_model}
""" if trace_model is not None else "")
