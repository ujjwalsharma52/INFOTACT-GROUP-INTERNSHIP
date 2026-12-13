import pandas as pd


def calculate_data_quality(data):
    """Calculate missing, duplicate, invalid and valid sensor records."""

    quality_df = data.copy()

    required_columns = [
        "container_id",
        "reading_time",
        "commodity",
        "temperature_c",
        "humidity_pct",
        "vibration_g"
    ]

    # Count missing values
    missing_counts = quality_df[required_columns].isna().sum()

    # Count blank container IDs without double-counting NaN values
    empty_container_ids = (
        quality_df["container_id"]
        .fillna("")
        .astype(str)
        .str.strip()
        .eq("")
    )

    blank_nonnull_container_ids = (
        empty_container_ids & quality_df["container_id"].notna()
    )

    missing_counts["container_id"] += int(
        blank_nonnull_container_ids.sum()
    )
    missing_total = int(missing_counts.sum())

    # Detect duplicate sensor records
    duplicate_columns = [
        "container_id",
        "reading_time",
        "commodity",
        "temperature_c",
        "humidity_pct",
        "vibration_g"
    ]

    duplicate_mask = quality_df.duplicated(
        subset=duplicate_columns,
        keep=False
    )
    duplicate_count = int(duplicate_mask.sum())

    # Detect invalid sensor values
    invalid_temperature = (
        quality_df["temperature_c"].notna()
        & ~quality_df["temperature_c"].between(-10, 60)
    )

    invalid_humidity = (
        quality_df["humidity_pct"].notna()
        & ~quality_df["humidity_pct"].between(0, 100)
    )

    invalid_vibration = (
        quality_df["vibration_g"].notna()
        & ~quality_df["vibration_g"].between(0, 10)
    )

    invalid_container_id = (
        quality_df["container_id"].notna()
        & empty_container_ids
    )

    invalid_mask = (
        invalid_temperature
        | invalid_humidity
        | invalid_vibration
        | invalid_container_id
    )
    invalid_count = int(invalid_mask.sum())

    # Identify records with missing required values
    missing_record_mask = (
        quality_df[required_columns].isna().any(axis=1)
        | empty_container_ids
    )

    # A valid record must be complete, unique and within valid ranges
    valid_mask = (
        ~missing_record_mask
        & ~duplicate_mask
        & ~invalid_mask
    )

    total_records = len(quality_df)
    valid_records = int(valid_mask.sum())

    quality_score = (
        (valid_records / total_records) * 100
        if total_records > 0
        else 0
    )

    return {
        "total_records": total_records,
        "missing_total": missing_total,
        "missing_counts": missing_counts,
        "duplicate_count": duplicate_count,
        "invalid_count": invalid_count,
        "valid_records": valid_records,
        "quality_score": quality_score,
        "duplicate_mask": duplicate_mask,
        "invalid_mask": invalid_mask,
        "missing_record_mask": missing_record_mask
    }
