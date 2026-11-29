import subprocess
import numpy as np
from scipy.fft import dctn, idctn

class ColorTranslator:
    
    def rgb_to_yuv(r,g,b):

        y = 0.257*r+0.504*g+0.098*b+16
        u = -0.148*r-0.291*g+0.439*b+128
        v = 0.439*r-0.368*g-0.071*b+128

        return(round(y),round(u),round(v))

    def yuv_to_rgb(y,u,v):

        r=1.164*(y-16)+1.596*(v-128)
        g=1.164*(y-16)-0.813*(v-128)-0.391*(u-128)
        b = 1.164*(y-16)+2.018*(u-128)

        r = max(0, min(255, round(r)))
        g = max(0, min(255, round(g)))
        b = max(0, min(255, round(b)))

        return(r,g,b)

    def resize(input_image, output_image, factor):
        subprocess.run(["ffmpeg", "-i", input_image, "-vf", f"scale=iw/{factor}:ih/{factor}", "-update", "1", output_image])

    def zigzag(matrix):
        result = []
        for s in range(15):
            for i in range(8):
                j = s-i
                if 0 <= j < 8:
                    if s % 2 == 0:
                        result.append(matrix[j][i])
                    else:
                        result.append(matrix[i][j])
        return result

    def inverse_zigzag(result):
        matrix = [[0 for j in range(8)] for i in range(8)]
        k = 0
        for s in range(15):
            for i in range(8):
                j = s-i
                if 0 <= j < 8:
                    if s % 2 == 0:
                        matrix[j][i] = result[k]
                    else:
                        matrix[i][j] = result[k]
                    k += 1
        return matrix

class DCT:
    
    Q = np.array([[16, 11, 10, 16, 24, 40, 51, 61],
        [12, 12, 14, 19, 26, 58, 60, 55],
        [14, 13, 16, 24, 40, 57, 69, 56],
        [14, 17, 22, 29, 51, 87, 80, 62],
        [18, 22, 37, 56, 68, 109, 103, 77],
        [24, 35, 55, 64, 81, 104, 113, 92],
        [49, 64, 78, 87, 103, 121, 120, 101],
        [72, 92, 95, 98, 112, 100, 103, 99]])
    
    def encode(matrix):
        return dctn(matrix, type=2, norm="ortho")

    def decode(matrix):
        return idctn(matrix, type=2, norm="ortho")

    def quantization_table(quality):
        if quality < 50:
            scale = 5000 // quality
        else:
            scale = 200-2*quality

        return np.clip((DCT.Q*scale+50)//100, 1, 255)
    
    def quantize(matrix, quality):
        return np.round(matrix / DCT.quantization_table(quality)).astype(int)

    def dequantize(matrix, quality):
        return matrix * DCT.quantization_table(quality)
    

#exercise 2

#for color in [(255,0,0), (0,255,0), (0,0,255)]:
    #yuv = ColorTranslator.rgb_to_yuv(color[0], color[1], color[2])
    #rgb = ColorTranslator.yuv_to_rgb(yuv[0], yuv[1], yuv[2])
    #print(color, yuv, rgb)

#exercise 4

#ColorTranslator.resize("kodim23.png", "ex4/test.png", 2)

#exercise 5 

"""matrix = [[i*8+j for j in range(8)] for i in range(8)]
result = ColorTranslator.zigzag(matrix)
print(result)
print(len(result))

reconstructed = ColorTranslator.inverse_zigzag(result)
print(reconstructed)
print(matrix == reconstructed)"""""

#exercise 6

matrix = [[i*8+j for j in range(8)] for i in range(8)]
encoded = DCT.encode(matrix)
decoded = DCT.decode(encoded)

print(encoded.round(2))
print(decoded.round(2))
print(np.allclose(matrix, decoded))

for quality in [90, 50, 10]:
    print("Quality:", quality)
    quantized = DCT.quantize(encoded, quality)
    print(quantized)
    print("Zeros:", np.count_nonzero(quantized == 0))

quantized = DCT.quantize(encoded, 50)
dequantized = DCT.dequantize(quantized, 50)
print(DCT.decode(dequantized).round(2))


    