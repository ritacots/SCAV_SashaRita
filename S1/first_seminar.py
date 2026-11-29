import subprocess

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

#exercise 1

#for color in [(255,0,0), (0,255,0), (0,0,255)]:
    #yuv = ColorTranslator.rgb_to_yuv(color[0], color[1], color[2])
    #rgb = ColorTranslator.yuv_to_rgb(yuv[0], yuv[1], yuv[2])
    #print(color, yuv, rgb)

#exercise 4

#ColorTranslator.resize("kodim23.png", "ex4/test.png", 2)

#exercise 5 

matrix = [[i*8+j for j in range(8)] for i in range(8)]
result = ColorTranslator.zigzag(matrix)
print(result)
print(len(result))

reconstructed = ColorTranslator.inverse_zigzag(result)
print(reconstructed)
print(matrix == reconstructed)




    