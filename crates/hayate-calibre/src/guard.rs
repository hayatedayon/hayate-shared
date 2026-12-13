//! 公開関数の中の panic を、呼ぶ側へ出さずに `Err` にする守り。
//!
//! 細工された `metadata.db` を読んで panic が起きても、呼ぶ側のプログラムが落ちないようにする。

/// panic の中身（`&str` か `String`）を、エラーのメッセージにする文字列にする。
fn panic_message(payload: &(dyn std::any::Any + Send)) -> String {
    if let Some(s) = payload.downcast_ref::<&str>() {
        (*s).to_string()
    } else if let Some(s) = payload.downcast_ref::<String>() {
        s.clone()
    } else {
        "non-string panic payload".to_string()
    }
}

/// エラーが文字列の `Result` を返す公開関数を守る。panic は `Err` にする。
///
/// `AssertUnwindSafe` で問題ないのは、クロージャが引数を借りるだけか、自分で作る値だけを
/// 持ち、panic したときは作りかけの値を返さずに捨てるので、途中の状態を呼ぶ側が見ないため。
pub(crate) fn guard_string<T>(f: impl FnOnce() -> Result<T, String>) -> Result<T, String> {
    match std::panic::catch_unwind(std::panic::AssertUnwindSafe(f)) {
        Ok(result) => result,
        Err(payload) => Err(format!("panicked: {}", panic_message(payload.as_ref()))),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_panic_becomes_an_error() {
        let err = guard_string::<()>(|| panic!("boom")).unwrap_err();
        assert_eq!(err, "panicked: boom");
        let err = guard_string::<()>(|| panic!("{}", String::from("formatted"))).unwrap_err();
        assert_eq!(err, "panicked: formatted");
        let err = guard_string::<()>(|| std::panic::panic_any(7_u32)).unwrap_err();
        assert_eq!(err, "panicked: non-string panic payload");
    }

    #[test]
    fn a_result_passes_through() {
        assert_eq!(guard_string(|| Ok(3)), Ok(3));
        assert_eq!(
            guard_string::<()>(|| Err("plain".to_string())),
            Err("plain".to_string())
        );
    }
}
