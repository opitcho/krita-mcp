# Blenders

Seven brushes that move, blur or pixelate the paint that is there. They add no paint, and `color` changes nothing. An apple in hard patches, and the same strokes over it with each of them:

![Blenders compared](blenders.webp)

| Brush | What it leaves | Works for | Limits |
|---|---|---|---|
| [k) Blender Basic](blenders/k-blender-basic.md) | Soft smears that fade out along the stroke. | soft transitions that follow the form | light pressure changes almost nothing |
| [k) Blender Blur](blenders/k-blender-blur.md) | An even blur without a direction. | smooth transitions without brush marks | also blurs outlines that it touches |
| [k) Blender Knife Edge](blenders/k-blender-knife-edge.md) | Thin, sharp slivers of colour pulled out of one area into the next. | scratches, sharp highlights, blades of grass | blends nothing |
| [k) Blender Pixelize](blenders/k-blender-pixelize.md) | Square blocks, each in one colour. | mosaics, censoring, pixel looks | blocks can stick out of the painted area |
| [k) Blender Rake](blenders/k-blender-rake.md) | Many fine parallel lines pulled out of one colour into the next. | hair, brushed metal, combed paint | crossing strokes turn into a net |
| [k) Blender Smear](blenders/k-blender-smear.md) | Smears with a clear front edge, as with a finger. | pushing edges, swirls | shows every stroke |
| [k) Blender Textured Soft](blenders/k-blender-textured-soft.md) | Soft smears made of fine streaks. | transitions that still look brushed | light pressure changes almost nothing |

They work only on paint in the same layer, so on an empty layer they paint nothing. In `draw`, the strokes that paint and the strokes that blend go on the same layer. At the edge of the paint they pull in the empty paper as well. The sizes and pressures in the pictures were chosen for each brush. The exact numbers are in the cards.
