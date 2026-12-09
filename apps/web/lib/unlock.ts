/** Browser-only PDF unlock (INV-1): the password goes to qpdf-wasm in this page and nowhere else. */
import createModule from "@neslinesli93/qpdf-wasm";

export function isEncrypted(bytes: Uint8Array): boolean {
  // /Encrypt sits in the trailer or an xref stream dictionary, whose position varies (linearized files put it first)
  return new TextDecoder("latin1").decode(bytes).includes("/Encrypt");
}

export class WrongPassword extends Error {}

export async function decrypt(bytes: Uint8Array, password: string): Promise<Uint8Array> {
  // qpdf binds console.error when its module is created and prints "invalid password" there; a wrong password is an expected answer, so that module gets a quiet copy
  const realError = console.error;
  console.error = (...a: unknown[]) => { if (!String(a[0]).startsWith("this.program:")) realError(...a); };
  let qpdf: Awaited<ReturnType<typeof createModule>>;
  try {
    qpdf = await createModule({ locateFile: () => "/qpdf.wasm", noInitialRun: true } as never);
  } finally {
    console.error = realError;
  }
  // the typings omit writeFile, which the Emscripten FS provides
  const fs = qpdf.FS as unknown as { writeFile(p: string, d: Uint8Array): void; readFile(p: string): Uint8Array };
  fs.writeFile("/input.pdf", bytes);
  const unlink = (qpdf.FS as unknown as { unlink(p: string): void }).unlink;
  try {
    const code = qpdf.callMain([`--password=${password}`, "--decrypt", "/input.pdf", "/output.pdf"]);
    if (code !== 0 && code !== 3) throw new WrongPassword(); // 3 = finished with warnings
    try {
      return fs.readFile("/output.pdf");
    } catch {
      throw new WrongPassword();
    }
  } finally {
    for (const p of ["/input.pdf", "/output.pdf"]) { try { unlink(p); } catch {} } // free the statement bytes; nothing else references the module, so it can be collected
  }
}
