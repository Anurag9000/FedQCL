import numpy as np

from scripts.incremental_streams import evaluation_view


def test_class_il_evaluation_keeps_test_images_aligned_with_filtered_labels():
    # Pixel values encode source IDs, so selecting the label rows without
    # selecting the same image rows fails this check deterministically.
    labels = np.repeat(np.arange(8), 2)
    images = np.zeros((len(labels), 32, 32, 3), dtype=np.uint8)
    images[:, 0, 0, 0] = np.arange(len(labels), dtype=np.uint8)

    pixels, selected_labels, source_ids = evaluation_view(
        images, labels, "class_il", task=1, classes_per_task=2)

    np.testing.assert_array_equal(source_ids, [4, 5, 6, 7])
    np.testing.assert_array_equal(selected_labels, labels[source_ids])
    np.testing.assert_array_equal(pixels[:, 0, 0, 0], images[source_ids, 0, 0, 0])


def test_domain_evaluation_keeps_all_rows_and_applies_transform_after_selection():
    labels = np.array([3, 1, 2], dtype=np.int64)
    images = np.arange(3 * 32 * 32 * 3, dtype=np.uint32).reshape(3, 32, 32, 3).astype(np.uint8)
    permutation = np.arange(1024, dtype=np.int32)[::-1].copy()

    pixels, selected_labels, source_ids = evaluation_view(
        images, labels, "domain_permuted", task=1,
        classes_per_task=2, permutation=permutation)

    np.testing.assert_array_equal(source_ids, [0, 1, 2])
    np.testing.assert_array_equal(selected_labels, labels)
    np.testing.assert_array_equal(pixels, images.reshape(3, 1024, 3)[:, permutation].reshape(3, 32, 32, 3))
