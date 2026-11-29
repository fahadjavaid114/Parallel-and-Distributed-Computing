#include "common.h"
#include <limits.h>
#include <stdint.h>

int main(int argc, char **argv)
{
    int rank, size;
    mpi_start(&argc, &argv, &rank, &size);
    if (size > INT_MAX / 11 || (size_t)size > SIZE_MAX / sizeof(int))
        mpi_fail("Too many ranks for integer exchange buffers.");

    int *local_data = malloc((size_t)size * sizeof(*local_data));
    int *recv_buf = malloc((size_t)size * sizeof(*recv_buf));
    if (!local_data || !recv_buf)
        mpi_fail("Cannot allocate exchange buffers.");

    for (int i = 0; i < size; ++i)
        local_data[i] = rank * 10 + i;
    recv_buf[rank] = local_data[rank];

    const int tag = 300;
    /* Visit peers in ascending order. Each pair has complementary operations.
       Among ranks still exchanging, the lowest unfinished pair can proceed,
       since any earlier peers in their schedules are already complete. */
    for (int peer = 0; peer < size; ++peer) {
        if (peer == rank)
            continue;
        if (rank < peer) {
            /* The lower rank sends the value addressed to the higher rank first. */
            MPI_CHECK(MPI_Send(&local_data[peer], 1, MPI_INT, peer, tag, MPI_COMM_WORLD));
            /* Store the higher rank's response at its index. */
            MPI_CHECK(MPI_Recv(&recv_buf[peer], 1, MPI_INT, peer, tag,
                               MPI_COMM_WORLD, MPI_STATUS_IGNORE));
        } else {
            /* The higher rank posts the receive first to match its partner. */
            MPI_CHECK(MPI_Recv(&recv_buf[peer], 1, MPI_INT, peer, tag,
                               MPI_COMM_WORLD, MPI_STATUS_IGNORE));
            /* Return the value addressed to the lower rank. */
            MPI_CHECK(MPI_Send(&local_data[peer], 1, MPI_INT, peer, tag, MPI_COMM_WORLD));
        }
    }

    int passed = 1;
    /* Emit lines in order using an extra ordered point-to-point print token. */
    const int print_tag = 301;
    int token = 0;
    if (rank > 0) {
        /* Wait for the previous rank to flush its complete result line. */
        MPI_CHECK(MPI_Recv(&token, 1, MPI_INT, rank - 1, print_tag,
                           MPI_COMM_WORLD, MPI_STATUS_IGNORE));
    }
    printf("Process %d: recv_buf = [", rank);
    for (int i = 0; i < size; ++i) {
        printf("%s%d", i == 0 ? "" : ", ", recv_buf[i]);
        if (recv_buf[i] != i * 10 + rank)
            passed = 0;
    }
    printf("] %s\n", passed ? "PASS" : "FAIL");
    fflush(stdout);
    if (rank + 1 < size) {
        /* Allow the next rank to print its result. */
        MPI_CHECK(MPI_Send(&token, 1, MPI_INT, rank + 1, print_tag, MPI_COMM_WORLD));
    }

    free(recv_buf);
    free(local_data);
    return mpi_finish(passed ? EXIT_SUCCESS : EXIT_FAILURE);
}

