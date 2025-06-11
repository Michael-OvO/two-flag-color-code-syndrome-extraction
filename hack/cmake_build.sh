#!/bin/bash
#SBATCH -p common
#SBATCH -c 10
#SBATCH --mem 20000
#SBATCH --chdir=/hpc/home/bp187/proj/steane/build
#SBATCH --job-name=cmake 
#SBATCH --output=logs/%x-%a-%A.out
#SBATCH -e logs/%x-%a-%A.err                         
set +e
cmake --build . --target online_decode --target find_488_d5_logicals --target lookup_tables 
S=$?
if [ "$S" != "0" ]; then
        echo "Failed to build."
        exit $S
fi

cd ..

hack/genconf
S=$?
if [ "$S" == "132" ]; then
    echo "Caught illegal instruction on `hostname` - attempting to requeue..."
    scontrol requeue $SLURM_JOBID
fi

echo "Success"