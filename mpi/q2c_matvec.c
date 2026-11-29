#include "common.h"

enum { M = 8 };

int main(int argc, char **argv)
{
    int rank, size;
    mpi_start(&argc, &argv, &rank, &size);
    if (M % size != 0) {
        if (rank == 0)
            fprintf(stderr, "The process count must divide %d.\n", M);
        return mpi_finish(EXIT_FAILURE);
    }

    int rows = M / size;
    int matrix[M][M], local[M][M], vector[M], partial[M], result[M];
    if (rank == 0) {
        for (int i = 0; i < M; ++i) {
            vector[i] = i + 1;
            for (int j = 0; j < M; ++j)
                matrix[i][j] = i + j;
        }
    }

    /* Share the full input vector with every rank. */
    MPI_CHECK(MPI_Bcast(vector, M, MPI_INT, 0, MPI_COMM_WORLD));
    /* Scatter contiguous groups of complete matrix rows. */
    MPI_CHECK(MPI_Scatter(matrix, rows * M, MPI_INT, local, rows * M, MPI_INT,
                          0, MPI_COMM_WORLD));
    for (int i = 0; i < rows; ++i) {
        partial[i] = 0;
        for (int j = 0; j < M; ++j)
            partial[i] += local[i][j] * vector[j];
    }
    /* Gather each rank's local result into the full vector in row order. */
    MPI_CHECK(MPI_Gather(partial, rows, MPI_INT, result, rows, MPI_INT, 0, MPI_COMM_WORLD));

    int passed = 1;
    if (rank == 0) {
        printf("p=%d y = [", size);
        for (int i = 0; i < M; ++i) {
            int expected = 0;
            for (int j = 0; j < M; ++j)
                expected += matrix[i][j] * vector[j];
            if (result[i] != expected)
                passed = 0;
            printf("%s%d", i == 0 ? "" : ", ", result[i]);
        }
        printf("]\nSerial comparison: %s\n", passed ? "PASS" : "FAIL");
    }
    return mpi_finish(passed ? EXIT_SUCCESS : EXIT_FAILURE);
}

