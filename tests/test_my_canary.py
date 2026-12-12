"""Test riêng cho bonus B1 (canary giữ nguyên bundle theo session)."""

from lab.canary import StickyRouter


def test_session_giu_nguyen_cohort_khi_tang_ti_le():
    r = StickyRouter()
    r.set_percent(5)
    ids = [f"ticket-{i}" for i in range(200)]
    first = {s: r.assign(s) for s in ids}
    r.set_percent(25)
    r.set_percent(50)
    # Session đã mở không được đổi bundle giữa chừng, dù bucket của nó < 50.
    assert all(r.assign(s) == first[s] for s in ids)
    # Phải có session stable ở 5% mà bucket < 50: nếu assign bốc thăm lại, test này sẽ bắt được.
    assert any(first[s] == "stable" and r.bucket(s) < 50 for s in ids)


def test_session_moi_theo_ti_le_hien_tai():
    r = StickyRouter()
    r.set_percent(50)
    s = next(f"new-{i}" for i in range(1000) if r.bucket(f"new-{i}") < 50)
    assert r.assign(s) == "canary"


def test_abort_drain_canary_va_session_moi_ve_stable():
    r = StickyRouter()
    r.set_percent(30)
    ids = [f"s{i}" for i in range(100)]
    before = {s: r.assign(s) for s in ids}
    drained = r.abort()
    assert drained == sorted(s for s, c in before.items() if c == "canary")
    assert r.canary_percent == 0
    # Session canary cũ vẫn giữ cohort (drain có kiểm soát), session mới đều stable.
    assert all(r.assign(s) == "canary" for s in drained)
    assert all(r.assign(f"after-{i}") == "stable" for i in range(50))


def test_end_session_giai_phong_assignment():
    r = StickyRouter()
    r.set_percent(100)
    assert r.assign("x") == "canary"
    r.end_session("x")
    r.set_percent(0)
    assert r.assign("x") == "stable"
