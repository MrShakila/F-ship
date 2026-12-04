import 'dart:io';
import 'package:image/image.dart' as img;

void main() {
  final file = File('assets/images/app_icon.png');
  if (!file.existsSync()) {
    print('Error: assets/images/app_icon.png not found');
    exit(1);
  }

  final bytes = file.readAsBytesSync();
  final original = img.decodeImage(bytes);
  if (original == null) {
    print('Error: Failed to decode image');
    exit(1);
  }

  print('Original dimensions: ${original.width} x ${original.height}');

  // Android 12 splash canvas size recommendation: 1152 x 1152
  // Safe circular zone diameter is ~768px (for transparent icon) or ~640px.
  // To ensure the wide infinity loop fits comfortably inside the circle without any edge clipping,
  // we scale the icon so its maximum dimension (width) is ~600px.
  const canvasSize = 1152;
  const targetIconWidth = 620;

  final scale = targetIconWidth / original.width;
  final targetIconHeight = (original.height * scale).round();

  print('Resizing icon to: $targetIconWidth x $targetIconHeight');
  final resizedIcon = img.copyResize(
    original,
    width: targetIconWidth,
    height: targetIconHeight,
    interpolation: img.Interpolation.cubic,
  );

  // Create transparent canvas
  final canvas = img.Image(
    width: canvasSize,
    height: canvasSize,
    numChannels: 4,
  );
  img.fill(canvas, color: img.ColorRgba8(0, 0, 0, 0));

  // Center the resized icon on the 1152x1152 canvas
  final x = (canvasSize - targetIconWidth) ~/ 2;
  final y = (canvasSize - targetIconHeight) ~/ 2;

  img.compositeImage(canvas, resizedIcon, dstX: x, dstY: y);

  final outputBytes = img.encodePng(canvas);
  final outputFile = File('assets/images/app_icon_splash.png');
  outputFile.writeAsBytesSync(outputBytes);

  print(
    'Successfully created padded splash icon: ${outputFile.path} (${canvasSize}x${canvasSize})',
  );
}
