def supported_time_decoders():
    return [l.strip() for l in open("conf/time_decoders").readlines()]


if __name__ == "__main__":
    print(supported_time_decoders())
