from concatenated_steane.noise import Noise


NOISE_MAP = {
    "sd": lambda args: Noise.SD(float(args.prob)),
    "wi2": lambda args: Noise.WI(float(args.prob), 2),
    "wi5": lambda args: Noise.WI(float(args.prob), 5),
    "wi10": lambda args: Noise.WI(float(args.prob), 10),
    "wi100": lambda args: Noise.WI(float(args.prob), 100),
    "wi1000": lambda args: Noise.WI(float(args.prob), 1000),
    "iti": lambda args: Noise.ITI(float(args.prob)),
    "shor_deferred": lambda args: Noise.Shor_Deferred(float(args.prob)),
    "cc": lambda args: Noise.CC(float(args.prob)),
    "pheno": lambda args: Noise.PHENO(float(args.prob)),
}
