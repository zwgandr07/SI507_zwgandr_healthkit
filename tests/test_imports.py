"""Import contracts: exact duplicates, device overlap, units, sleep, and bad input."""
import io
import zipfile
from datetime import date, datetime

import pytest

from healthkit.io import load_apple, load_csv, merge_intervals, sleep_by_day


def xml_record(kind="StepCount", value="100", unit="count", source="Apple Watch",
               start="2020-01-01 10:00:00 +0000", end="2020-01-01 11:00:00 +0000"):
    return (f'<Record type="HKQuantityTypeIdentifier{kind}" value="{value}" unit="{unit}" '
            f'sourceName="{source}" startDate="{start}" endDate="{end}"/>')


def xml(*rows):
    return ("<HealthData>" + "".join(rows) + "</HealthData>").encode()


def test_exact_duplicates_and_devices_do_not_double_count():
    watch = xml_record()
    dataset = load_apple(xml(watch, watch, xml_record(source="iPhone", value="70")))
    assert dataset.records[0].value == 100
    assert "duplicates removed: 1" in dataset.notes[0]
    preferred = load_apple(xml(watch, xml_record(source="iPhone", value="70")), preferred_source="iPhone")
    assert preferred.records[0].value == 70


def test_midnight_splitting_and_export_local_date():
    dataset = load_apple(xml(xml_record(value="120", start="2020-01-01 23:00:00 -0500",
                                        end="2020-01-02 01:00:00 -0500")))
    assert [(r.day, r.value) for r in dataset.records] == [(date(2020, 1, 1), 60), (date(2020, 1, 2), 60)]


def test_weight_conversion_and_latest_measurement():
    dataset = load_apple(xml(xml_record(kind="BodyMass", value="100", unit="lb"),
                             xml_record(kind="BodyMass", value="50", unit="kg",
                                        start="2020-01-01 12:00:00 +0000", end="2020-01-01 12:00:00 +0000")))
    assert dataset.records[0].value == 50
    pounds = load_apple(xml(xml_record(kind="BodyMass", value="100", unit="lb")))
    assert pounds.records[0].value == pytest.approx(45.359237)


def test_heart_rate_is_mean_not_sum():
    dataset = load_apple(xml(xml_record(kind="RestingHeartRate", value="50", unit="count/min"),
                             xml_record(kind="RestingHeartRate", value="70", unit="count/min",
                                        start="2020-01-01 12:00:00 +0000", end="2020-01-01 12:00:00 +0000")))
    assert dataset.records[0].value == 60


def test_invalid_units_and_negative_values_are_reported():
    dataset = load_apple(xml(xml_record(), xml_record(value="-1"), xml_record(unit="kg")))
    assert len(dataset.records) == 1
    assert "skipped: 2" in dataset.notes[0]


def test_sleep_union_does_not_sum_overlapping_stages():
    def t(s):
        return datetime.fromisoformat(s)
    intervals = [(t("2020-01-01T23:00"), t("2020-01-02T07:00")),
                 (t("2020-01-02T01:00"), t("2020-01-02T02:00"))]
    assert sleep_by_day(intervals) == {date(2020, 1, 2): 8}
    assert len(merge_intervals(intervals)) == 1


def test_sleep_xml_excludes_in_bed_and_awake():
    base = 'type="HKCategoryTypeIdentifierSleepAnalysis" sourceName="Apple Watch" '
    def sleep(value, start, end):
        return f'<Record {base} value="HKCategoryValueSleepAnalysis{value}" startDate="{start}" endDate="{end}"/>'
    data = xml(sleep("InBed", "2020-01-01 22:00:00 +0000", "2020-01-02 08:00:00 +0000"),
               sleep("AsleepCore", "2020-01-01 23:00:00 +0000", "2020-01-02 07:00:00 +0000"),
               sleep("AsleepUnspecified", "2020-01-02 00:00:00 +0000", "2020-01-02 06:00:00 +0000"))
    dataset = load_apple(data)
    assert dataset.records[0].value == 8
    assert dataset.records[0].day == date(2020, 1, 2)


def test_zip_input_without_extracting_paths():
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as archive:
        archive.writestr("apple_health_export/export.xml", xml(xml_record()))
        archive.writestr("../../unwanted.txt", "never extracted")
    assert load_apple(stream.getvalue(), "export.zip").records[0].value == 100


def test_missing_or_multiple_xml_members_rejected():
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as archive:
        archive.writestr("a/export.xml", xml(xml_record()))
        archive.writestr("b/export.xml", xml(xml_record()))
    with pytest.raises(ValueError, match="exactly one"):
        load_apple(stream.getvalue(), "export.zip")


@pytest.mark.parametrize("data", [b"<bad", b"<Other/>", b"<HealthData/>",
    b'<!DOCTYPE x [<!ENTITY e "boom">]><HealthData>&e;</HealthData>'])
def test_bad_empty_and_entity_xml_rejected(data):
    with pytest.raises(ValueError):
        load_apple(data)


def test_csv_contract_rejects_duplicates_and_bad_columns():
    with pytest.raises(ValueError):
        load_csv(b"day,value\n2020-01-01,3\n")
    line = "p01,2020-01-01,steps,2,count,test\n"
    with pytest.raises(ValueError, match="Duplicate"):
        load_csv(("subject,date,metric,value,unit,source\n" + line + line).encode())
