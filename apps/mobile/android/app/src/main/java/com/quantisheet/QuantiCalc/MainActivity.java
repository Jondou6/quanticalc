package com.quantisheet.QuantiCalc;

import android.os.Bundle;
import androidx.activity.EdgeToEdge;
import com.getcapacitor.BridgeActivity;

public class MainActivity extends BridgeActivity {

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        registerPlugin(PrintPlugin.class);      // Print / PDF
        super.onCreate(savedInstanceState);
        EdgeToEdge.enable(this);
    }
}
