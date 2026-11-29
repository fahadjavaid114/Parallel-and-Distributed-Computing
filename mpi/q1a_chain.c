#include "common.h"

int main(int argc, char **argv)
{
    int rank, size;
    mpi_start(&argc, &argv, &rank, &size);
    if (size != 4) {
        if (rank == 0)
            fprintf(stderr, "Run this program with exactly 4 MPI processes.\n");
        return mpi_finish(EXIT_FAILURE);
    }

    int value = 42;
    int received = 0;
    const int first_tag = 100;
    if (rank > 0) {
        /* Receive the previous step using its distinct tag. */
        MPI_CHECK(MPI_Recv(&received, 1, MPI_INT, rank - 1, first_tag + rank - 1,
                           MPI_COMM_WORLD, MPI_STATUS_IGNORE));
        value = received;
    }
    if (rank == 1)
        value *= 2;
    if (rank == 2)
        value += 10;

    if (rank == 0)
        printf("Process 0: initialized 42, sent 42 to P1\n");
    else if (rank == 3)
        printf("Process 3: received %d from P2, final value %d\n", received, value);
    else
        printf("Process %d: received %d from P%d, sent %d to P%d\n",
               rank, received, rank - 1, value, rank + 1);
    fflush(stdout);

    if (rank < 3) {
        /* Forward the transformed value to the next step in the chain. */
        MPI_CHECK(MPI_Send(&value, 1, MPI_INT, rank + 1, first_tag + rank, MPI_COMM_WORLD));
    }
    return mpi_finish(rank == 3 && value != 94 ? EXIT_FAILURE : EXIT_SUCCESS);
}

