// Usage: swift print/make_qr.swift <url> <out.png> [rose|instagram] [logo-file]
// Writes a QR code and reads it back to verify.
//   default    — plain square modules in Rose wine
//   rose       — round dots in a wine-to-rose gradient with the rose from the logo in the centre
//                (pass assets/rose-official-logo.avif as the 4th argument)
//   instagram  — round dots in an orange-to-pink gradient with a camera glyph in the centre
import AppKit
import CoreImage

let args = CommandLine.arguments
let url = args[1]
let style = args.count > 3 ? args[3] : "plain"

// 1. Module matrix (1 px per module, includes Core Image's 1-module margin).
let filter = CIFilter(name: "CIQRCodeGenerator")!
filter.setValue(url.data(using: .utf8)!, forKey: "inputMessage")
filter.setValue("Q", forKey: "inputCorrectionLevel")
let ciContext = CIContext()
let raw = filter.outputImage!
let rawCG = ciContext.createCGImage(raw, from: raw.extent)!
let full = rawCG.width
var gray = [UInt8](repeating: 255, count: full * full)
let grayCtx = CGContext(data: &gray, width: full, height: full, bitsPerComponent: 8, bytesPerRow: full,
                        space: CGColorSpaceCreateDeviceGray(), bitmapInfo: CGImageAlphaInfo.none.rawValue)!
grayCtx.draw(rawCG, in: CGRect(x: 0, y: 0, width: full, height: full))
let n = full - 2                       // modules per side, margin removed
func dark(_ col: Int, _ row: Int) -> Bool { gray[(row + 1) * full + (col + 1)] < 128 }  // row 0 = top

// 2. Draw at high resolution.
let scale = 40
let size = n * scale
let rgb = CGColorSpaceCreateDeviceRGB()
let ctx = CGContext(data: nil, width: size, height: size, bitsPerComponent: 8, bytesPerRow: 0, space: rgb,
                    bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
ctx.setFillColor(.white)
ctx.fill(CGRect(x: 0, y: 0, width: size, height: size))
let s = CGFloat(scale)
// Module rect in drawing space (origin bottom-left, so flip rows).
func cell(_ col: Int, _ row: Int) -> CGRect { CGRect(x: CGFloat(col) * s, y: CGFloat(n - 1 - row) * s, width: s, height: s) }
func rgbColor(_ hex: Int) -> CGColor {
    CGColor(red: CGFloat((hex >> 16) & 255) / 255, green: CGFloat((hex >> 8) & 255) / 255, blue: CGFloat(hex & 255) / 255, alpha: 1)
}

if style == "plain" {
    ctx.setFillColor(rgbColor(0x4b2c34))
    for row in 0..<n { for col in 0..<n where dark(col, row) { ctx.fill(cell(col, row)) } }
} else {
    let shapes = CGMutablePath()
    func inFinder(_ col: Int, _ row: Int) -> Bool {
        (col < 7 && row < 7) || (col >= n - 7 && row < 7) || (col < 7 && row >= n - 7)
    }
    let hole = 7                                    // centre cut-out, in modules
    let lo = (n - hole) / 2, hi = lo + hole
    for row in 0..<n {
        for col in 0..<n where dark(col, row) && !inFinder(col, row) {
            if col >= lo && col < hi && row >= lo && row < hi { continue }
            shapes.addEllipse(in: cell(col, row).insetBy(dx: s * 0.06, dy: s * 0.06))
        }
    }
    // Finder patterns: rounded ring plus a round eye, like the Instagram card.
    for (col, row) in [(0, 0), (n - 7, 0), (0, n - 7)] {
        let box = CGRect(x: CGFloat(col) * s, y: CGFloat(n - 7 - row) * s, width: 7 * s, height: 7 * s)
        shapes.addRoundedRect(in: box, cornerWidth: 2.1 * s, cornerHeight: 2.1 * s)
        shapes.addRoundedRect(in: box.insetBy(dx: s, dy: s), cornerWidth: 1.3 * s, cornerHeight: 1.3 * s)
        shapes.addEllipse(in: box.insetBy(dx: 2 * s, dy: 2 * s))
    }
    let glyph = CGRect(x: CGFloat(lo) * s, y: CGFloat(n - hi) * s, width: CGFloat(hole) * s, height: CGFloat(hole) * s)
        .insetBy(dx: 0.55 * s, dy: 0.55 * s)
    let g = glyph.width
    if style == "instagram" {
        // Camera glyph.
        shapes.addRoundedRect(in: glyph, cornerWidth: g * 0.27, cornerHeight: g * 0.27)
        shapes.addRoundedRect(in: glyph.insetBy(dx: g * 0.105, dy: g * 0.105), cornerWidth: g * 0.17, cornerHeight: g * 0.17)
        shapes.addEllipse(in: glyph.insetBy(dx: g * 0.25, dy: g * 0.25))
        shapes.addEllipse(in: glyph.insetBy(dx: g * 0.345, dy: g * 0.345))
        let dot = g * 0.075
        shapes.addEllipse(in: CGRect(x: glyph.maxX - g * 0.255 - dot, y: glyph.maxY - g * 0.255 - dot, width: dot * 2, height: dot * 2))
    } else {
        // The rose bloom cropped from the left of the official logo.
        let src = CGImageSourceCreateWithURL(URL(fileURLWithPath: args[4]) as CFURL, nil)!
        let logo = CGImageSourceCreateImageAtIndex(src, 0, nil)!
        let w = CGFloat(logo.width), h = CGFloat(logo.height)
        let bloom = logo.cropping(to: CGRect(x: w * 0.118, y: h * 0.15, width: w * 0.183, height: h * 0.52))!
        let fit = min(glyph.width / CGFloat(bloom.width), glyph.height / CGFloat(bloom.height)) * 1.08
        let bw = CGFloat(bloom.width) * fit, bh = CGFloat(bloom.height) * fit
        ctx.interpolationQuality = .high
        ctx.draw(bloom, in: CGRect(x: glyph.midX - bw / 2, y: glyph.midY - bh / 2, width: bw, height: bh))
    }

    let colors = style == "instagram" ? [0xF27A1A, 0xEE4B3A, 0xD62976] : [0x4B2C34, 0x74404A, 0xB36F78]
    let gradient = CGGradient(colorsSpace: rgb, colors: colors.map(rgbColor) as CFArray, locations: [0, 0.55, 1])!
    ctx.addPath(shapes)
    ctx.clip(using: .evenOdd)
    ctx.drawLinearGradient(gradient, start: CGPoint(x: 0, y: size), end: CGPoint(x: size, y: 0), options: [])
}

let image = ctx.makeImage()!
try! NSBitmapImageRep(cgImage: image).representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: args[2]))

// 3. Verify at roughly phone-camera scale, with a white quiet zone as it appears on the flyer.
let ci = CIImage(cgImage: image)
let padded = ci.composited(over: CIImage(color: .white).cropped(to: ci.extent.insetBy(dx: -4 * s, dy: -4 * s)))
let small = padded.transformed(by: CGAffineTransform(scaleX: 0.2, y: 0.2))
let detector = CIDetector(ofType: CIDetectorTypeQRCode, context: ciContext, options: nil)!
let found = (detector.features(in: small).first as? CIQRCodeFeature)?.messageString
print(found == url ? "QR OK (\(n)x\(n) modules): \(found!)" : "QR FAILED: \(found ?? "nothing decoded")")
