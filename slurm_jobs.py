import os
import sys 

if __name__=="__main__":
    task_id = os.getenv("SLURM_ARRAY_TASK_ID")
    if task_id is None:
        task_id = 0
    dir =  "/hpc/group/brownlab/jw927/results" if len(sys.argv) == 1 else sys.argv[1]
    if not os.path.exists(dir):
        raise ValueError(f"Directory {dir} does not exist")
    with open(f"{dir}/{task_id}.csv", "w") as f:
        f.write(f"hello {task_id}\n")
