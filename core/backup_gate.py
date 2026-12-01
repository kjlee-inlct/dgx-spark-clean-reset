"""삭제 계획과 실제 백업 artifact를 연결. 완전 복구 미확인 유형은 fail closed."""
from backup.data_backup import verify
import reset_plan as rp
from core.restore_evidence import image_evidence

def check(plan,directory):
    manifest=verify(directory)
    if manifest.get("plan")!=rp.digest(plan) or manifest.get("daemon")!=plan["docker"]["daemon"]:
        raise ValueError("backup does not match plan or daemon")
    rows=manifest["entries"]
    items=plan["docker"]["items"]
    if len(rows)!=len(items): raise ValueError("backup coverage mismatch")
    evidence=[]
    for index,(item,row) in enumerate(zip(items,rows)):
        if row.get("item")!=item: raise ValueError("backup target mismatch")
        if item["kind"]!="image" or row.get("coverage")!="IMAGE_ARCHIVE":
            raise ValueError("deletion blocked: recoverable data backup not implemented for "+item["kind"])
        evidence.append(image_evidence(directory,manifest,row,index))
    return rp.digest({"manifest":manifest,"restore_evidence":evidence})
