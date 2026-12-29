# pictures for the graphics chip: pack.sh WORK GAMEDIR
cd $1; K="ktx/bin/ktx create --assign-tf srgb --generate-mipmap --encode uastc --zstd 18"; export LD_LIBRARY_PATH=ktx/lib
$K --format R8G8B8_SRGB --layers 7 --uastc-quality 1 --uastc-rdo --uastc-rdo-l .8 rooms/stuff_{0,1,2,3,4,5,6}.png $2/stuff.ktx2
$K --format R8G8B8_SRGB --uastc-quality 1 --uastc-rdo --uastc-rdo-l .8 rooms/things.png $2/things.ktx2
$K --format R8G8B8A8_SRGB --uastc-quality 2 rooms/goods.png $2/goods.ktx2
