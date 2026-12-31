// Puts the voices of the first level (folder packs) and the icon inside the program.
use std::{env, fs, path::Path};
fn main() {
    println!("cargo:rerun-if-changed=packs");
    let root = env::var("CARGO_MANIFEST_DIR").unwrap();
    let mut s = String::from("pub static PACKS: &[(&str, &[u8])] = &[\n");
    if let Ok(d) = fs::read_dir(Path::new(&root).join("packs")) {
        let mut names: Vec<String> = d.filter_map(|e| e.ok()).map(|e| e.file_name().to_string_lossy().into_owned()).filter(|n| n.ends_with(".bin")).collect();
        names.sort();
        for n in names {
            s += &format!("    ({n:?}, include_bytes!(concat!(env!(\"CARGO_MANIFEST_DIR\"), \"/packs/{n}\"))),\n");
        }
    }
    s += "];\n";
    fs::write(Path::new(&env::var("OUT_DIR").unwrap()).join("packs.rs"), s).unwrap();
    if env::var("CARGO_CFG_TARGET_OS").as_deref() == Ok("windows") {
        let mut r = winresource::WindowsResource::new();
        r.set_icon("icon.ico").set("ProductName", "Vietnamese Path").set("FileDescription", "Vietnamese Path").set("CompanyName", "Phùng Quang Hưng").set("LegalCopyright", "© 2026 Phùng Quang Hưng, pureeye.art");
        r.compile().unwrap();
    }
}
