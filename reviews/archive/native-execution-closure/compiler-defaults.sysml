package CompilerDefaultProbe {
    private import ScalarValues::*;

    calc def Original {
        in x : Real default 3;
        in y : Real;
        return result : Real = x * y;
    }

    calc def Inherited :> Original {
        in :>> x;
        in :>> y;
    }

    calc def Invoked {
        in x : Real;
        in y : Real;
        return result : Real = Original(x, y);
    }
}
