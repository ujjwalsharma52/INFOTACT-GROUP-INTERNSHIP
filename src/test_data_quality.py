
import pandas as pd

from data_quality import calculate_data_quality


def create_valid_record():
    return {
        "container_id": "CONT-001",
        "reading_time": pd.Timestamp("2026-12-05 10:00:00"),
        "commodity": "Rice",
        "temperature_c": 28.5,
        "humidity_pct": 65.0,
        "vibration_g": 2.5
    }


def test_valid_record():
    df = pd.DataFrame([create_valid_record()])

    result = calculate_data_quality(df)

    assert result["total_records"] == 1
    assert result["valid_records"] == 1
    assert result["quality_score"] == 100.0
    assert result["missing_total"] == 0
    assert result["duplicate_count"] == 0
    assert result["invalid_count"] == 0


def test_missing_values():
    record = create_valid_record()
    record["humidity_pct"] = None

    df = pd.DataFrame([record])

    result = calculate_data_quality(df)

    assert result["missing_total"] == 1
    assert result["valid_records"] == 0
    assert result["quality_score"] == 0


def test_duplicate_records():
    record = create_valid_record()

    df = pd.DataFrame([record, record])

    result = calculate_data_quality(df)

    assert result["duplicate_count"] == 2
    assert result["valid_records"] == 0
    assert result["quality_score"] == 0


def test_invalid_sensor_readings():
    record = create_valid_record()
    record["temperature_c"] = 75
    record["humidity_pct"] = 120
    record["vibration_g"] = 15

    df = pd.DataFrame([record])

    result = calculate_data_quality(df)

    assert result["invalid_count"] == 1
    assert result["valid_records"] == 0
    assert result["quality_score"] == 0


def test_missing_container_id_not_double_counted():
    record = create_valid_record()
    record["container_id"] = None

    df = pd.DataFrame([record])

    result = calculate_data_quality(df)

    assert result["missing_total"] == 1


def test_empty_dataset():
    columns = [
        "container_id",
        "reading_time",
        "commodity",
        "temperature_c",
        "humidity_pct",
        "vibration_g"
    ]

    df = pd.DataFrame(columns=columns)

    result = calculate_data_quality(df)

    assert result["total_records"] == 0
    assert result["valid_records"] == 0
    assert result["quality_score"] == 0
