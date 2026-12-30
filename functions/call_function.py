from google.genai import types

from functions.index import (
    get_file_content,
    get_files_info,
    run_python_file,
    write_file,
)

WORKING_DIR = "calculator"
FUNCTIONS = {
    "get_files_info": get_files_info,
    "get_file_content": get_file_content,
    "write_file": write_file,
    "run_python_file": run_python_file,
}


from google.genai import types

from functions.index import (
    get_file_content,
    get_files_info,
    run_python_file,
    write_file,
)

WORKING_DIR = "calculator"

FUNCTIONS = {
    "get_files_info": get_files_info,
    "get_file_content": get_file_content,
    "write_file": write_file,
    "run_python_file": run_python_file,
}


def call_function(call: types.FunctionCall, verbose: bool = False) -> types.Part:
    """Run the function the model asked for and wrap its result for the model."""
    if verbose:
        print(f"Calling function: {call.name}({call.args})")
    else:
        print(f" - Calling function: {call.name}")

    function = FUNCTIONS.get(call.name or "")
    if function is None:
        response = {"error": f"Unknown function: {call.name}"}
    else:
        args = dict(call.args or {})
        args["working_directory"] = WORKING_DIR
        try:
            response = {"result": function(**args)}
        except TypeError as e:
            response = {"error": f"Bad arguments for {call.name}: {e}"}

    return types.Part(
        function_response=types.FunctionResponse(
            id=call.id, name=call.name, response=response
        )
    )