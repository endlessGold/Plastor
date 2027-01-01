//! MH_BASELINE에 변경 전 release 실행 파일의 절대 경로를 지정한다.
//! cargo test --release --test bundle -- --ignored --nocapture
use std::fs;
use std::path::Path;
use std::process::Command;
use std::time::{Duration, Instant};

fn generate(bin: &Path, out: &Path) -> Duration {
    let args = serde_json::json!({"out": out, "prefix": "dev", "start": 1000, "count": 12});
    let start = Instant::now();
    let result = Command::new(bin)
        .arg("bundle")
        .arg(args.to_string())
        .output()
        .unwrap();
    let elapsed = start.elapsed();
    assert!(result.status.success(), "{result:?}");
    let report: serde_json::Value = serde_json::from_slice(&result.stdout).unwrap();
    assert_eq!(report["판정"], "PASS");
    assert_eq!(report["요약"]["과제_수"], 12);
    elapsed
}

// 목록의 지문에 포함되지 않은 PNG와 메타데이터도 바이트 단위로 비교한다.
fn compare(before: &Path, after: &Path) -> usize {
    let names = |dir: &Path| {
        let mut files: Vec<_> = fs::read_dir(dir)
            .unwrap()
            .map(|e| e.unwrap().file_name())
            .collect();
        files.sort();
        files
    };
    let files = names(before);
    assert_eq!(files, names(after));
    let mut count = 0;
    for name in files {
        let (a, b) = (before.join(&name), after.join(&name));
        if a.is_dir() {
            count += compare(&a, &b);
        } else {
            assert!(
                fs::read(&a).unwrap() == fs::read(&b).unwrap(),
                "파일 불일치: {name:?}"
            );
            count += 1;
        }
    }
    count
}

#[test]
#[ignore = "변경 전 실행 파일과 같은 장비에서 순서대로 측정"]
fn identical_bundle_in_half_the_time() {
    let baseline = std::env::var_os("MH_BASELINE").expect("MH_BASELINE 필요");
    let root = std::env::temp_dir().join(format!("mh-bundle-{}", std::process::id()));
    fs::create_dir(&root).unwrap();
    let (a, b) = (root.join("before"), root.join("after"));
    let before = generate(Path::new(&baseline), &a);
    let after = generate(Path::new(env!("CARGO_BIN_EXE_mh")), &b);
    let count = compare(&a, &b);
    fs::remove_dir_all(&root).unwrap();
    println!("동일한 파일 {count}개, 변경 전 {before:.2?}, 변경 후 {after:.2?}");
    assert_eq!(count, 97);
    assert!(after * 2 <= before, "실행 시간이 절반을 넘음");
}
