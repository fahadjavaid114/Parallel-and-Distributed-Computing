#include "common.h"
#include <string.h>

enum { RING_TAG = 200 };

static int blocking_ring(int rank, int next, int previous)
{
    int received = rank;
    if (next == rank)
        return received;  /* The one-rank ring already holds its own value. */

    if (rank % 2 == 0) {
        /* Even ranks start by sending their rank clockwise. */
        MPI_CHECK(MPI_Send(&rank, 1, MPI_INT, next, RING_TAG, MPI_COMM_WORLD));
        /* Complete the exchange by receiving from the previous rank. */
        MPI_CHECK(MPI_Recv(&received, 1, MPI_INT, previous, RING_TAG,
                           MPI_COMM_WORLD, MPI_STATUS_IGNORE));
    } else {
        /* Odd ranks post a receive first to break the circular send dependency. */
        MPI_CHECK(MPI_Recv(&received, 1, MPI_INT, previous, RING_TAG,
                           MPI_COMM_WORLD, MPI_STATUS_IGNORE));
        /* Forward this rank once its incoming message has arrived. */
        MPI_CHECK(MPI_Send(&rank, 1, MPI_INT, next, RING_TAG, MPI_COMM_WORLD));
    }
    return received;
}

static int nonblocking_ring(int rank, int next, int previous)
{
    int received = -1;
    MPI_Request requests[2];
    /* Post the receive before starting the nonblocking send. */
    MPI_CHECK(MPI_Irecv(&received, 1, MPI_INT, previous, RING_TAG,
                        MPI_COMM_WORLD, &requests[0]));
    /* Start sending this rank while the receive is outstanding. */
    MPI_CHECK(MPI_Isend(&rank, 1, MPI_INT, next, RING_TAG,
                        MPI_COMM_WORLD, &requests[1]));
    /* Complete both operations before reading the receive buffer or returning. */
    MPI_CHECK(MPI_Waitall(2, requests, MPI_STATUSES_IGNORE));
    return received;
}

int main(int argc, char **argv)
{
    int rank, size;
    mpi_start(&argc, &argv, &rank, &size);
    if (argc != 2 || (strcmp(argv[1], "blocking") && strcmp(argv[1], "nonblocking"))) {
        if (rank == 0)
            fprintf(stderr, "Usage: q1b_ring blocking|nonblocking\n");
        return mpi_finish(EXIT_FAILURE);
    }

    int next = (rank + 1) % size;
    int previous = rank == 0 ? size - 1 : rank - 1;
    int received = strcmp(argv[1], "blocking") == 0
        ? blocking_ring(rank, next, previous) : nonblocking_ring(rank, next, previous);

    printf("Process %d: sent %d to P%d, received %d from P%d\n",
           rank, rank, next, received, previous);
    return mpi_finish(received == previous ? EXIT_SUCCESS : EXIT_FAILURE);
}

