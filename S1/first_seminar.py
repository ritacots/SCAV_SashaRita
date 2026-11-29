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

#exercise 1

#for color in [(255,0,0), (0,255,0), (0,0,255)]:
    #yuv = ColorTranslator.rgb_to_yuv(color[0], color[1], color[2])
    #rgb = ColorTranslator.yuv_to_rgb(yuv[0], yuv[1], yuv[2])
    #print(color, yuv, rgb)


#exercise 4

ColorTranslator.resize("kodim23.png", "ex4/test.png", 2)
    