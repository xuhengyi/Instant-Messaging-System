from functools import wraps

from utils.utils_request import request_failed

MAX_CHAR_LENGTH = 255
MAX_USERNAME_LENGTH = 50
MAX_PASSWD_LENGTH = 20
MAX_PHONE_LENGTH = 20

# A decorator function for processing `require` in view function.
def CheckRequire(check_fn):
    @wraps(check_fn)
    def decorated(*args, **kwargs):
        try:
            return check_fn(*args, **kwargs)
        except Exception as e:
            # Handle exception e
            error_code = -2 if len(e.args) < 2 else e.args[1]
            return request_failed(error_code, e.args[0], 400)  # Refer to below
    return decorated


# Here err_code == -2 denotes "Error in request body"
# Now this function is ONLY used for retrieve request body data fields, there will be NO type conversion here
# @param type is now used for type checking
def require(body, key, type, err_msg=None, err_code=-2):
    # check if key exist
    if key not in body.keys():
        raise KeyError(err_msg if err_msg is not None
                       else f"Invalid parameters. Expected `{key}`, but not found.", err_code)

    val = body[key]

    err_msg = f"Invalid parameters. Expected `{key}` to be `{type}` type."\
                if err_msg is None else err_msg
    # check type
    if type == "int":
        try:
            assert isinstance(val, int)
        except:
            raise KeyError(err_msg, err_code)

    elif type == "string":
        try:
            assert isinstance(val, str)
        except:
            raise KeyError(err_msg, err_code)

    elif type == "dict":
        try:
            assert isinstance(val, dict)
        except:
            raise KeyError(err_msg, err_code)
    
    elif type == "list":
        try:
            assert isinstance(val, list)
            return val
        except:
            raise KeyError(err_msg, err_code)

    else:
        raise NotImplementedError(f"Type `{type}` not implemented.", err_code)

    # if pass check type, return val directly
    return val

# this function should ONLY be used for retrieving url parsing data (str | None) in GET method
# @param val: Query param from url parsing, should ALWAYS be str
# @param TYPE: fit API definition
# @return val as TYPE
# conversion failure will throw 400
def require_get(val, TYPE, err_code=-1):
    try:
        assert isinstance(val, str)
    except:
        raise KeyError(f"url parsing data expected str, but {type(val)} caught", err_code)

    err_msg = f"Convert from {type(val)} to {TYPE} is not allowed. Bad query param."

    if TYPE == 'int':
        try:
            val = int(val)
        except:
            raise KeyError(err_msg, err_code)

    elif TYPE == 'string':
        val = str(val)

    # ...
    return val

# @param rec as a dict of all params to be checked
# @return bad_params as a list of keys in rec that rec[k] is invalid
def check_valid_param(rec: dict) -> list[str]:
    bad_params = []
    if 'username' in rec and not (0<len(rec['username'])<=MAX_USERNAME_LENGTH):
        bad_params.append("username")
    if 'password' in rec and not (0<len(rec['password'])<=MAX_PASSWD_LENGTH):
        bad_params.append("password")

    # ...
    return bad_params