"""복원 시험 보고서와 백업 manifest의 정확한 연결. 로컬 기록은 인증 서명이 아니다."""
from backup.data_backup import artifact,private_dir
import reset_plan as rp

def image_evidence(directory,manifest,row,index):
    d=private_dir(directory)
    report=rp.load(artifact(d,f"image-trial-{index:04d}.json"))
    expected={"schema":1,"status":"OBSERVED_IMAGE_LOAD","source_daemon":manifest["daemon"],
              "image":row["item"]["target"],"archive_sha256":row["sha256"],
              "manifest_sha256":rp.digest(manifest)}
    if any(report.get(k)!=v for k,v in expected.items()):
        raise ValueError("image restore evidence mismatch")
    test=report.get("test_daemon")
    if not isinstance(test,str) or not test.strip() or test==manifest["daemon"]:
        raise ValueError("independent test daemon required")
    return rp.digest(report)

def volume_evidence(directory,manifest,row,report_name):
    d=private_dir(directory)
    report=rp.load(artifact(d,report_name))
    expected={"schema":1,"status":"OBSERVED_ROUNDTRIP","source_daemon":manifest["daemon"],
              "source_volume":manifest["volume"],"archive_sha256":row["sha256"],
              "inventory_digest":row["inventory_digest"],"manifest_sha256":rp.digest(manifest)}
    if any(report.get(k)!=v for k,v in expected.items()):
        raise ValueError("volume restore evidence mismatch")
    if not report.get("daemon") or not isinstance(report.get("volume"),str) or not report["volume"].startswith("clean-reset-trial-") or report["volume"]==manifest["volume"]:
        raise ValueError("invalid trial identity")
    return rp.digest(report)
