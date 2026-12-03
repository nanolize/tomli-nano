import atheris

with atheris.instrument_imports():
    from math import isnan
    import sys
    import warnings

    import tomli_w

    import tomli

# Without the cache every input runs the same lines of code.
tomli._re.cached_tz = tomli._re.cached_tz.__wrapped__

warnings.simplefilter("ignore")


def test_one_input(input_bytes: bytes) -> None:
    data = atheris.FuzzedDataProvider(input_bytes).ConsumeUnicode(sys.maxsize)

    try:
        toml_obj = tomli.loads(data)
    except (tomli.TOMLDecodeError, RecursionError):
        return
    except BaseException:
        print_err(data)
        raise

    try:
        recovered_data = tomli_w.dumps(toml_obj)
    except RecursionError:
        return
    except BaseException:
        print_err(data)
        raise

    roundtripped_obj = tomli.loads(recovered_data)
    normalize_toml_obj(roundtripped_obj)
    normalize_toml_obj(toml_obj)
    if roundtripped_obj != toml_obj:
        sys.stderr.write(
            f"Original dict:\n{toml_obj}\nRoundtripped dict:\n{roundtripped_obj}\n"
        )
        sys.stderr.flush()
        print_err(data)
        raise Exception("Dicts not equal after roundtrip")


def print_err(data):
    codepoints = [hex(ord(char)) for char in data]
    sys.stderr.write(f"Input was {type(data)}:\n{data}\nCodepoints:\n{codepoints}\n")
    sys.stderr.flush()


def normalize_toml_obj(toml_obj: dict) -> None:
    """Replace NaNs, which never compare equal, by "nan"; iterative, because
    documents can nest deeper than the recursion limit."""
    containers = [toml_obj]
    for container in containers:
        is_dict = isinstance(container, dict)
        for key, value in container.items() if is_dict else enumerate(container):
            if isinstance(value, float) and isnan(value):
                container[key] = "nan"
            elif isinstance(value, (dict, list)):
                containers.append(value)


def main():
    # sys.argv carries the libFuzzer options.
    atheris.Setup(sys.argv, test_one_input)
    atheris.Fuzz()


if __name__ == "__main__":
    main()
