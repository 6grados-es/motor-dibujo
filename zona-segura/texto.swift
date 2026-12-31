// Lee el texto de cada imagen con el lector del Mac (Vision). Una línea JSON por imagen: {"f":ruta,"t":[[texto,confianza,x0,y0,x1,y1],…]} en píxeles.
import Foundation; import Vision; import CoreGraphics; import ImageIO
let rutas = Array(CommandLine.arguments.dropFirst()); let cola = DispatchQueue(label: "sal")
DispatchQueue.concurrentPerform(iterations: 4) { h in
  for i in stride(from: h, to: rutas.count, by: 4) { autoreleasepool {
    guard let s = CGImageSourceCreateWithURL(URL(fileURLWithPath: rutas[i]) as CFURL, nil), let im = CGImageSourceCreateImageAtIndex(s, 0, nil) else { return }
    let r = VNRecognizeTextRequest(); r.recognitionLevel = .accurate; r.recognitionLanguages = ["es-ES", "en-US"]; r.usesLanguageCorrection = false; r.minimumTextHeight = 0.008
    try? VNImageRequestHandler(cgImage: im).perform([r]); let w = Double(im.width), a = Double(im.height)
    let t: [[Any]] = (r.results ?? []).compactMap { o in guard let c = o.topCandidates(1).first else { return nil }; let b = o.boundingBox
      return [c.string, Double(c.confidence), Double(b.minX) * w, (1 - Double(b.maxY)) * a, Double(b.maxX) * w, (1 - Double(b.minY)) * a] }
    let d = try! JSONSerialization.data(withJSONObject: ["f": rutas[i], "t": t]); cola.sync { print(String(data: d, encoding: .utf8)!) } } } }
